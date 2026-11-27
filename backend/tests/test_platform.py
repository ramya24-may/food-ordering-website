import hashlib
import hmac
from datetime import date, timedelta
from io import BytesIO
from PIL import Image
from app.services import gateway


def order(c, h, method="cod"):
    assert c.put("cart/1", headers=h, json={"quantity": 1}).is_success
    payload = {
        "method": method,
        "request_key": "test-order-unique",
        "coupon": "LEAF15",
        "recipient": "Test Customer",
        "phone": "9000000000",
        "address": "24 Test Street, Bengaluru",
    }
    r = c.post("orders", headers=h, json=payload)
    assert r.status_code == 201, r.text
    return r.json(), payload


def test_menu_search_diet_sort(c):
    assert c.get("health").json()["status"] == "ok"
    assert c.get("foods").json()["total"] >= 30
    assert len(c.get("categories").json()) == 7
    rows = c.get("foods", params={"q": "dosa", "veg": True, "sort": "low"}).json()[
        "items"
    ]
    assert rows and all(r["veg"] and "dosa" in r["name"].lower() for r in rows)
    assert [r["price"] for r in rows] == sorted(r["price"] for r in rows)
    assert c.get("foods/1").json()["rating"] >= 1
    assert c.get("foods/10000").status_code == 404
    assert c.get("foods?page=0").status_code == 422


def test_register_login_validation_logout(c):
    data = {
        "name": "Test Guest",
        "email": "guest@example.com",
        "password": "StrongLocal!123",
    }
    assert c.post("auth/register", json={**data, "role": "admin"}).status_code == 422
    r = c.post("auth/register", json=data)
    assert r.status_code == 201 and r.json()["user"]["role"] == "customer"
    assert c.post("auth/register", json=data).status_code == 409
    assert (
        c.post(
            "auth/login", json={"email": data["email"], "password": "wrong"}
        ).status_code
        == 401
    )
    h = {"Authorization": "Bearer " + r.json()["token"]}
    assert c.get("me", headers=h).status_code == 200
    assert c.post("auth/logout", headers=h).status_code == 204
    assert c.get("me", headers=h).status_code == 401


def test_admin_permissions(c, customer):
    for path in ["admin/orders", "admin/customers", "admin/coupons", "admin/overview"]:
        assert c.get(path).status_code == 401
        assert c.get(path, headers=customer).status_code == 403


def test_cart_math_coupon_and_removal(c, customer):
    def qty(n):
        return c.put("cart/1", headers=customer, json={"quantity": n})

    assert qty(21).status_code == 422
    assert qty(1).json()["delivery"] == 3500
    cart = c.get("cart?coupon=leaf15", headers=customer).json()
    assert (cart["subtotal"], cart["discount"], cart["total"]) == (32900, 4935, 31465)
    assert qty(2).json()["delivery"] == 0
    assert c.get("cart?coupon=INVALID", headers=customer).status_code == 422
    assert qty(0).json()["total"] == 0


def test_checkout_replay_snapshot_and_status(c, customer, admin):
    o, data = order(c, customer)
    assert c.post("orders", json=data, headers=customer).json()["id"] == o["id"]
    assert not c.get("cart", headers=customer).json()["items"]
    food = c.get("foods/1").json()
    fields = {
        k: food[k]
        for k in [
            "name",
            "description",
            "image",
            "price",
            "category_id",
            "veg",
            "available",
        ]
    }
    assert c.put(
        "admin/foods/1", headers=admin, json={**fields, "price": 100}
    ).is_success
    path = "admin/orders/" + str(o["id"])
    assert c.patch(path, headers=admin, json={"status": "Delivered"}).status_code == 409
    for status in ["Confirmed", "Preparing", "Out for Delivery", "Delivered"]:
        r = c.patch(path, headers=admin, json={"status": status})
        assert r.status_code == 200 and r.json()["status"] == status
    assert (
        r.json()["payment_status"] == "Paid"
        and r.json()["items"][0]["unit_price"] == 32900
    )
    assert c.post(f"orders/{o['id']}/cancel", headers=customer).status_code == 409
    assert c.get("admin/overview", headers=admin).json()["revenue"] >= o["total"]


def test_cancel_and_reorder(c, customer):
    o, _ = order(c, customer)
    assert (
        c.post(f"orders/{o['id']}/cancel", headers=customer).json()["status"]
        == "Cancelled"
    )
    assert (
        c.post(f"orders/{o['id']}/reorder", headers=customer).json()["items"][0][
            "quantity"
        ]
        == 1
    )


def test_ownership(c, customer, admin):
    o, _ = order(c, customer)
    assert c.post(f"orders/{o['id']}/cancel", headers=admin).status_code == 404


def test_reviews_only_after_delivery(c, customer):
    assert (
        c.put(
            "foods/2/review",
            headers=customer,
            json={"stars": 5, "comment": "Excellent dosa."},
        ).status_code
        == 403
    )
    assert (
        c.put(
            "foods/1/review",
            headers=customer,
            json={"stars": 3, "comment": "An updated review."},
        ).status_code
        == 200
    )
    assert c.get("foods/1").json()["rating"] == 3


def test_addresses_favourites_and_profile(c, customer):
    a = c.post(
        "me/addresses",
        headers=customer,
        json={
            "label": "Work",
            "phone": "9988776655",
            "address": "Test Street number twelve",
        },
    ).json()
    assert any(
        x["id"] == a["id"] for x in c.get("me/addresses", headers=customer).json()
    )
    assert c.delete(f"me/addresses/{a['id']}", headers=customer).status_code == 204
    assert c.put("me/favourites/2", headers=customer).is_success
    assert c.get("me/favourites", headers=customer).json()[0]["id"] == 2
    assert c.delete("me/favourites/2", headers=customer).is_success
    assert (
        c.patch(
            "me",
            headers=customer,
            json={"name": "New Name", "email": "new@example.com"},
        ).json()["name"]
        == "New Name"
    )
    assert (
        c.put(
            "me/password",
            headers=customer,
            json={"current": "CustomerDemo!24", "new": "SomeNewPass!24"},
        ).status_code
        == 204
    )
    assert c.get("me", headers=customer).status_code == 401


def test_catalog_admin_images(c, admin):
    headers = admin
    category = c.post(
        "admin/categories", headers=headers, json={"name": "Specials"}
    ).json()["id"]
    assert c.put(
        f"admin/categories/{category}", headers=headers, json={"name": "Daily specials"}
    ).is_success
    buf = BytesIO()
    Image.new("RGB", (24, 24)).save(buf, "PNG")
    image = c.post(
        "admin/images",
        headers=headers,
        files={"file": ("dish.png", buf.getvalue(), "image/png")},
    ).json()["image"]
    assert (
        c.post(
            "admin/images",
            headers=headers,
            files={"file": ("bad.png", b"bad", "image/png")},
        ).status_code
        == 422
    )
    data = {
        "name": "Lemon rice",
        "description": "Rice with lemon and peanuts.",
        "image": image,
        "category_id": category,
        "price": 9900,
        "veg": True,
        "available": True,
    }
    fid = c.post("admin/foods", headers=headers, json=data).json()["id"]
    assert c.get(f"foods/{fid}").json()["image"] == image
    assert c.delete(f"admin/categories/{category}", headers=headers).status_code == 409
    assert c.delete(f"admin/foods/{fid}", headers=headers).is_success
    assert c.get(f"foods/{fid}").status_code == 404


def test_coupons_and_customer_management(c, customer, admin):
    data = {
        "code": "SMALL10",
        "percent": 10,
        "minimum": 50000,
        "active": True,
        "expires": str(date.today() + timedelta(days=1)),
    }
    cid = c.post("admin/coupons", headers=admin, json=data).json()["id"]
    assert c.get("cart?coupon=SMALL10", headers=customer).status_code == 422
    assert c.put(
        f"admin/coupons/{cid}", headers=admin, json={**data, "active": False}
    ).is_success
    assert "SMALL10" not in [item["code"] for item in c.get("offers").json()]
    uid = c.get("me", headers=customer).json()["id"]
    assert c.get(f"admin/orders?customer={uid}", headers=admin).json()["total"] >= 1
    assert c.patch(
        f"admin/customers/{uid}", headers=admin, json={"active": False}
    ).is_success
    assert c.get("me", headers=customer).status_code == 401


def test_gateway_disabled(c, customer):
    assert c.get("payments/config").json() == {"online": False}
    assert c.put("cart/1", headers=customer, json={"quantity": 1}).is_success
    r = c.post(
        "orders",
        headers=customer,
        json={
            "method": "razorpay",
            "request_key": "demo-key-123",
            "recipient": "Test User",
            "phone": "9876543210",
            "address": "Sample street 123",
        },
    )
    assert r.status_code == 503


def test_razorpay_signature_amount_capture_and_recovery(
    c, customer, admin, monkeypatch
):
    import secrets

    secret = secrets.token_hex(32)
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_fixture")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", secret)
    o, _ = order(c, customer, "razorpay")
    record = {
        "id": "pay_sample",
        "order_id": "order_sample",
        "currency": "INR",
        "amount": o["total"],
        "status": "authorized",
    }

    def provider(method, path, payload=None):
        if method == "POST":
            assert payload["amount"] == o["total"] and payload["currency"] == "INR"
            return {"id": "order_sample"}
        if path.endswith("/payments"):
            return {"items": [record]}
        return record

    monkeypatch.setattr(gateway, "call", provider)
    path = f"payments/{o['id']}/"
    assert (
        c.post(path + "intent", headers=customer).json()["order_id"] == "order_sample"
    )
    assert (
        c.patch(
            f"admin/orders/{o['id']}", headers=admin, json={"status": "Confirmed"}
        ).status_code
        == 409
    )
    proof = {"payment_id": "pay_sample", "signature": "0" * 64}
    assert c.post(path + "verify", headers=customer, json=proof).status_code == 400
    proof["signature"] = hmac.new(
        secret.encode(), b"order_sample|pay_sample", hashlib.sha256
    ).hexdigest()
    assert c.post(path + "verify", headers=customer, json=proof).status_code == 409
    record.update(status="captured", amount=1)
    assert c.post(path + "verify", headers=customer, json=proof).status_code == 409
    record["amount"] = o["total"]
    assert c.post(path + "refresh", headers=customer).json()["payment_status"] == "Paid"
    assert (
        c.post(path + "verify", headers=customer, json=proof).json()["payment_status"]
        == "Paid"
    )
