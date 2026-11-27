import React, { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Trash2, ArrowRight, ShoppingBag } from "lucide-react";
import { api, money, message } from "../api";
import { useQuery, useShop } from "../state";
import {
  Action,
  Empty,
  Field,
  Heading,
  Pager,
  Qty,
  Status,
  Totals,
} from "../ui";
import { Form } from "./Account";
import { pay } from "../payment";
export function Cart() {
  const { cart, setQty, notify } = useShop(),
    [coupon, C] = useState(sessionStorage.getItem("leaf.coupon") || ""),
    [code, K] = useState(coupon);
  const bill = useQuery(
    "/cart?coupon=" +
      encodeURIComponent(coupon) +
      "&v=" +
      (cart?.items.map((i) => i.food_id + "-" + i.quantity).join(",") || ""),
  );
  function apply(newCode) {
    sessionStorage.setItem("leaf.coupon", newCode);
    C(newCode);
    K(newCode);
    bill.reload();
  }
  const data = bill.data;
  return (
    <main className="wrap">
      <span className="eyebrow">YOUR ORDER</span>
      <h1>Shopping bag</h1>
      <Status query={bill} />
      {bill.error && coupon && (
        <button onClick={() => apply("")}>Remove coupon</button>
      )}
      {data &&
        (data.items.length ? (
          <div className="checkout-grid">
            <div>
              {data.items.map((i) => (
                <article className="bag-row" key={i.food_id}>
                  <img src={i.image} alt={i.name} />
                  <div>
                    <Link to={"/dish/" + i.food_id}>
                      <h3>{i.name}</h3>
                    </Link>
                    <small>
                      {money(i.price)} each {i.available ? "" : " · Sold out"}
                    </small>
                  </div>
                  <Qty
                    value={i.quantity}
                    onChange={(q) => setQty(i.food_id, q)}
                  />
                  <strong>{money(i.price * i.quantity)}</strong>
                  <Action
                    aria-label={"Remove " + i.name}
                    onClick={() => setQty(i.food_id, 0)}
                  >
                    <Trash2 size={16} />
                  </Action>
                </article>
              ))}
            </div>
            <aside className="panel">
              <h2>Order summary</h2>
              <Totals data={data} />
              <form
                className="inline-form"
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    await api.get("/cart", { params: { coupon: code } });
                    apply(code.trim().toUpperCase());
                    notify("Bag updated");
                  } catch (err) {
                    notify(message(err));
                  }
                }}
              >
                <input
                  aria-label="Coupon code"
                  placeholder="Coupon code"
                  value={code}
                  onChange={(e) => K(e.target.value)}
                />
                <button>Apply</button>
              </form>
              {coupon && (
                <button onClick={() => apply("")}>Remove {coupon}</button>
              )}
              {data.items.every((i) => i.available) && (
                <Link className="btn primary wide" to="/checkout">
                  Checkout <ArrowRight size={17} />
                </Link>
              )}
              <small>Free delivery on subtotals of ₹499 or more.</small>
            </aside>
          </div>
        ) : (
          <Empty
            title="Your bag is empty"
            text="Pick a dish from the kitchen to start your order."
          />
        ))}
    </main>
  );
}
export function Checkout() {
  const { user, setCart, notify } = useShop(),
    nav = useNavigate(),
    coupon = sessionStorage.getItem("leaf.coupon") || "",
    bill = useQuery("/cart?coupon=" + encodeURIComponent(coupon)),
    addresses = useQuery("/me/addresses"),
    config = useQuery("/payments/config");
  const [address, A] = useState(""),
    [phone, P] = useState(""),
    [method, M] = useState("cod");
  const key = useRef(crypto.randomUUID());
  async function submit(v) {
    const order = (
      await api.post("/orders", {
        ...v,
        address,
        phone,
        method,
        coupon,
        request_key: key.current,
      })
    ).data;
    sessionStorage.removeItem("leaf.coupon");
    setCart({ items: [] });
    nav("/orders");
    notify("Order #" + order.id + " placed");
    if (method === "razorpay") {
      try {
        await pay(order);
        notify("Payment verified");
        window.dispatchEvent(new Event("orders-update"));
      } catch (e) {
        notify(message(e));
      }
    }
  }
  return (
    <main className="wrap">
      <Link className="back" to="/cart">
        ← Your bag
      </Link>
      <h1>Checkout</h1>
      <Status query={bill} />
      {bill.error && <Link to="/cart">Edit bag and coupon</Link>}
      {bill.data &&
        (bill.data.items.length ? (
          <div className="checkout-grid">
            <section className="panel">
              <h2>Delivery details</h2>
              <Status query={addresses} />
              <Form
                button={
                  method === "cod" ? "Place cash order" : "Place order and pay"
                }
                onSave={submit}
              >
                {addresses.data?.length > 0 && (
                  <Field label="Use a saved address">
                    <select
                      defaultValue=""
                      onChange={(e) => {
                        let a = addresses.data.find(
                          (a) => a.id === +e.target.value,
                        );
                        A(a?.address || "");
                        P(a?.phone || "");
                      }}
                    >
                      <option value="">Enter delivery address</option>
                      {addresses.data.map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.label} · {a.address}
                        </option>
                      ))}
                    </select>
                  </Field>
                )}
                <Field
                  label="Recipient"
                  name="recipient"
                  defaultValue={user.name}
                  minLength={2}
                />
                <Field label="Full address and PIN code">
                  <textarea
                    required
                    minLength={8}
                    maxLength={400}
                    value={address}
                    onChange={(e) => A(e.target.value)}
                  />
                </Field>
                <Field label="Contact number">
                  <input
                    required
                    type="tel"
                    minLength={8}
                    maxLength={18}
                    value={phone}
                    onChange={(e) => P(e.target.value)}
                  />
                </Field>
                <Field label="Payment method">
                  <select value={method} onChange={(e) => M(e.target.value)}>
                    <option value="cod">Cash on delivery</option>
                    {config.data?.online && (
                      <option value="razorpay">Razorpay test checkout</option>
                    )}
                  </select>
                </Field>
                <Status query={config} />
              </Form>
            </section>
            <aside className="panel">
              <h2>Order summary</h2>
              {bill.data.items.map((i) => (
                <p key={i.food_id}>
                  {i.quantity} × {i.name}
                </p>
              ))}
              {coupon && <p>Coupon · {coupon}</p>}
              <Totals data={bill.data} />
            </aside>
          </div>
        ) : (
          <Empty
            title="Your bag is empty"
            text="Choose your dishes before checkout."
          />
        ))}
    </main>
  );
}
export function OrderCard({ order: o, admin = false, after }) {
  const { setCart, notify } = useShop(),
    nav = useNavigate();
  const next = {
    Pending: "Confirmed",
    Confirmed: "Preparing",
    Preparing: "Out for Delivery",
    "Out for Delivery": "Delivered",
  }[o.status];
  return (
    <article className="order-card">
      <div className="section-head">
        <div>
          <small>{new Date(o.created).toLocaleString()}</small>
          <h3>Order #{o.id}</h3>
        </div>
        <span className="pill">{o.status}</span>
      </div>
      <p>{o.items.map((i) => i.quantity + " × " + i.name).join(" · ")}</p>
      <div className="order-meta">
        <strong>{money(o.total)}</strong>
        <span>
          {o.method === "cod" ? "Cash on delivery" : "Razorpay"} ·{" "}
          {o.payment_status}
        </span>
      </div>
      <details>
        <summary>Order details</summary>
        <p>
          {o.recipient} · {o.phone}
          <br />
          {o.address}
          {admin && o.customer && (
            <>
              <br />
              {o.customer.email}
            </>
          )}
        </p>
        {o.items.map((i) => (
          <div key={i.food_id} className="row">
            <Link to={"/dish/" + i.food_id}>
              {i.name} × {i.quantity}
            </Link>
            <span>{money(i.unit_price * i.quantity)}</span>
          </div>
        ))}
        {o.coupon && <p>Coupon · {o.coupon}</p>}
        <Totals data={o} />
      </details>
      <div className="actions">
        {admin ? (
          next &&
          (o.method === "cod" || o.payment_status === "Paid") && (
            <Action
              className="primary"
              onClick={async () => {
                await api.patch("/admin/orders/" + o.id, { status: next });
                after();
              }}
            >
              Mark {next.toLowerCase()}
            </Action>
          )
        ) : (
          <Action
            onClick={async () => {
              setCart((await api.post("/orders/" + o.id + "/reorder")).data);
              nav("/cart");
            }}
          >
            Order again
          </Action>
        )}
        {o.cancellable && (
          <Action
            onClick={async () => {
              if (!confirm("Cancel order #" + o.id + "?")) return;
              if (admin)
                await api.patch("/admin/orders/" + o.id, {
                  status: "Cancelled",
                });
              else await api.post("/orders/" + o.id + "/cancel");
              after();
            }}
          >
            Cancel order
          </Action>
        )}
        {!admin &&
          o.method === "razorpay" &&
          o.payment_status === "Awaiting" && (
            <>
              <Action
                className="primary"
                onClick={async () => {
                  await pay(o);
                  after();
                  notify("Payment verified");
                }}
              >
                Complete payment
              </Action>
              <Action
                onClick={async () => {
                  const r = await api.post("/payments/" + o.id + "/refresh");
                  after();
                  notify("Payment status: " + r.data.payment_status);
                }}
              >
                Check payment
              </Action>
            </>
          )}
      </div>
    </article>
  );
}
export function Orders() {
  const [page, P] = useState(1),
    orders = useQuery("/orders?page=" + page);
  useEffect(() => {
    window.addEventListener("orders-update", orders.reload);
    return () => window.removeEventListener("orders-update", orders.reload);
  }, []);
  return (
    <main className="wrap compact">
      <span className="eyebrow">YOUR ACCOUNT</span>
      <div className="section-head">
        <h1>Your orders</h1>
        <button onClick={orders.reload}>Refresh status</button>
      </div>
      <Status query={orders} />
      {orders.data?.total === 0 && (
        <Empty
          title="No orders yet"
          text="Your receipts and kitchen updates will appear here."
        />
      )}
      {orders.data?.items.map((o) => (
        <OrderCard key={o.id} order={o} after={orders.reload} />
      ))}
      <Pager page={page} size={10} total={orders.data?.total || 0} onPage={P} />
    </main>
  );
}
