import React, { useState } from "react";
import { Link, NavLink, useParams, useSearchParams } from "react-router-dom";
import {
  BarChart3,
  ClipboardList,
  Utensils,
  Users,
  Ticket,
  Tags,
} from "lucide-react";
import { api, money } from "../api";
import { useQuery, useShop } from "../state";
import { Action, Field, Pager, Status, Heading } from "../ui";
import { Form } from "./Account";
import { OrderCard } from "./Orders";
const tabs = [
  ["overview", "Overview", BarChart3],
  ["orders", "Orders", ClipboardList],
  ["menu", "Food items", Utensils],
  ["categories", "Categories", Tags],
  ["customers", "Customers", Users],
  ["coupons", "Coupons", Ticket],
];
export function Admin() {
  const { tab = "overview" } = useParams();
  return (
    <main className="wrap operations">
      <aside>
        <span className="eyebrow">KITCHEN OFFICE</span>
        <h2>Management</h2>
        <nav>
          {tabs.map(([id, name, Icon]) => (
            <NavLink
              key={id}
              className={tab === id ? "selected" : ""}
              to={"/admin/" + id}
            >
              <Icon size={17} />
              {name}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="admin-body">
        <h1>{tabs.find((t) => t[0] === tab)?.[1] || "Page unavailable"}</h1>
        {
          {
            overview: <Overview />,
            orders: <AdminOrders />,
            menu: <Foods />,
            categories: <Categories />,
            customers: <Customers />,
            coupons: <Coupons />,
          }[tab]
        }
      </div>
    </main>
  );
}
function Overview() {
  const q = useQuery("/admin/overview"),
    d = q.data;
  return (
    <>
      <Status query={q} />
      {d && (
        <>
          <div className="metrics">
            {[
              ["Revenue", money(d.revenue)],
              ["Orders", d.orders],
              ["Customers", d.customers],
              ["Food items", d.foods],
            ].map(([k, v]) => (
              <div key={k}>
                <small>{k}</small>
                <strong>{v}</strong>
              </div>
            ))}
          </div>
          <section className="panel">
            <h2>Delivered revenue</h2>
            <p>Last seven days · INR</p>
            <div className="bars">
              {d.days.map((day) => (
                <div key={day.date}>
                  <small>{money(day.revenue)}</small>
                  <i
                    style={{
                      height:
                        Math.max(
                          2,
                          (day.revenue /
                            Math.max(1, ...d.days.map((x) => x.revenue))) *
                            100,
                        ) + "px",
                    }}
                  />
                  <small>{day.date.slice(5)}</small>
                </div>
              ))}
            </div>
          </section>
          <section className="panel">
            <h2>Best-selling dishes</h2>
            {d.best.map((f) => (
              <div className="row" key={f.id}>
                <Link to={"/dish/" + f.id}>{f.name}</Link>
                <strong>{f.sold} sold</strong>
              </div>
            ))}
          </section>
          <Heading title="Recent orders" link="All orders" to="/admin/orders" />
          {d.recent.map((o) => (
            <div className="row" key={o.id}>
              <span>
                #{o.id} · {o.recipient}
              </span>
              <span>
                {o.status} · {money(o.total)}
              </span>
            </div>
          ))}
        </>
      )}
    </>
  );
}
function AdminOrders() {
  const [page, P] = useState(1),
    [params] = useSearchParams(),
    q = useQuery(
      "/admin/orders?page=" +
        page +
        (params.get("customer") ? "&customer=" + params.get("customer") : ""),
    );
  return (
    <>
      {params.has("customer") && (
        <Link to="/admin/orders">Clear customer filter</Link>
      )}
      <Status query={q} />
      {q.data?.items.map((o) => (
        <OrderCard admin order={o} key={o.id} after={q.reload} />
      ))}
      {q.data?.total === 0 && <p>No orders found.</p>}
      <Pager page={page} total={q.data?.total || 0} size={15} onPage={P} />
    </>
  );
}
function Foods() {
  const [page, P] = useState(1),
    [search, S] = useState(""),
    q = useQuery(
      "/foods?size=12&page=" + page + "&q=" + encodeURIComponent(search),
    ),
    cats = useQuery("/categories"),
    [edit, E] = useState(null);
  return (
    <>
      <div className="toolbar">
        <input
          aria-label="Find a dish"
          placeholder="Find a dish"
          value={search}
          onChange={(e) => {
            S(e.target.value);
            P(1);
          }}
        />
        <button className="primary" onClick={() => E({})}>
          Add dish
        </button>
      </div>
      <Status query={cats} />
      {edit && (
        <FoodForm
          key={edit.id || "new"}
          food={edit}
          cats={cats.data || []}
          close={() => E(null)}
          saved={() => {
            E(null);
            q.reload();
          }}
        />
      )}
      <Status query={q} />
      {q.data?.items.map((f) => (
        <div className="manage-row" key={f.id}>
          <img src={f.image} alt="" />
          <div>
            <strong>{f.name}</strong>
            <small>
              {money(f.price)} · {f.available ? "Available" : "Sold out"}
            </small>
          </div>
          <button onClick={() => E(f)}>Edit</button>
          <Action
            onClick={async () => {
              if (confirm("Remove " + f.name + " from the menu?")) {
                await api.delete("/admin/foods/" + f.id);
                q.reload();
              }
            }}
          >
            Delete
          </Action>
        </div>
      ))}
      <Pager page={page} total={q.data?.total || 0} size={12} onPage={P} />
    </>
  );
}
function FoodForm({ food: f, cats, close, saved }) {
  return (
    <section className="panel">
      <div className="section-head">
        <h2>{f.id ? "Edit dish" : "New dish"}</h2>
        <button onClick={close}>Close</button>
      </div>
      <Form
        onSave={async (v) => {
          let image = f.image;
          if (v.photo.size) {
            const body = new FormData();
            body.append("file", v.photo);
            image = (await api.post("/admin/images", body)).data.image;
          }
          const data = {
            name: v.name,
            description: v.description,
            category_id: +v.category,
            price: Math.round(+v.rupees * 100),
            veg: v.diet === "veg",
            available: v.status === "yes",
            image,
          };
          if (f.id) await api.put("/admin/foods/" + f.id, data);
          else await api.post("/admin/foods", data);
          saved();
        }}
      >
        <Field
          label="Dish name"
          name="name"
          defaultValue={f.name}
          minLength={2}
        />
        <Field label="Description">
          <textarea
            name="description"
            required
            minLength={8}
            defaultValue={f.description}
          />
        </Field>
        <Field label="Category">
          <select required name="category" defaultValue={f.category_id}>
            {cats.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </Field>
        <Field
          label="Price in rupees"
          name="rupees"
          type="number"
          min=".01"
          step=".01"
          defaultValue={f.id ? f.price / 100 : ""}
        />
        <div className="twocol">
          <Field label="Diet">
            <select name="diet" defaultValue={f.veg === false ? "meat" : "veg"}>
              <option value="veg">Vegetarian</option>
              <option value="meat">Non-vegetarian</option>
            </select>
          </Field>
          <Field label="Availability">
            <select
              name="status"
              defaultValue={f.available === false ? "no" : "yes"}
            >
              <option value="yes">Available</option>
              <option value="no">Sold out</option>
            </select>
          </Field>
        </div>
        <Field label={f.id ? "Replace photo (optional)" : "Food photo"}>
          <input
            type="file"
            name="photo"
            required={!f.id}
            accept="image/jpeg,image/webp,image/png"
          />
        </Field>
      </Form>
    </section>
  );
}
function Categories() {
  const q = useQuery("/categories"),
    [edit, E] = useState(null);
  return (
    <>
      <Form
        key={edit?.id || 0}
        button={edit ? "Rename category" : "Add category"}
        onSave={async (v) => {
          if (edit) await api.put("/admin/categories/" + edit.id, v);
          else await api.post("/admin/categories", v);
          E(null);
          q.reload();
        }}
      >
        <Field
          name="name"
          label="Category name"
          defaultValue={edit?.name}
          minLength={2}
        />
      </Form>
      {edit && <button onClick={() => E(null)}>Cancel edit</button>}
      <Status query={q} />
      {q.data?.map((c) => (
        <div className="row" key={c.id}>
          <strong>{c.name}</strong>
          <div className="actions">
            <button onClick={() => E(c)}>Rename</button>
            <Action
              onClick={async () => {
                if (confirm("Delete this category?")) {
                  await api.delete("/admin/categories/" + c.id);
                  q.reload();
                }
              }}
            >
              Delete
            </Action>
          </div>
        </div>
      ))}
    </>
  );
}
function Customers() {
  const [page, P] = useState(1),
    q = useQuery("/admin/customers?page=" + page);
  return (
    <>
      <Status query={q} />
      {q.data?.items.map((c) => (
        <div className="row" key={c.id}>
          <div>
            <strong>{c.name}</strong>
            <small>
              {c.email} · {c.active ? "Active" : "Disabled"}
            </small>
          </div>
          <div className="actions">
            <Link className="btn" to={"/admin/orders?customer=" + c.id}>
              History
            </Link>
            <Action
              onClick={async () => {
                if (confirm("Change account access for " + c.name + "?")) {
                  await api.patch("/admin/customers/" + c.id, {
                    active: !c.active,
                  });
                  q.reload();
                }
              }}
            >
              {c.active ? "Disable" : "Enable"}
            </Action>
          </div>
        </div>
      ))}
      <Pager page={page} total={q.data?.total || 0} size={20} onPage={P} />
    </>
  );
}
function Coupons() {
  const q = useQuery("/admin/coupons"),
    [edit, E] = useState(null);
  return (
    <>
      <button className="primary" onClick={() => E({})}>
        Create coupon
      </button>
      {edit && (
        <section className="panel">
          <div className="section-head">
            <h2>{edit.id ? "Edit coupon" : "New coupon"}</h2>
            <button onClick={() => E(null)}>Close</button>
          </div>
          <Form
            key={edit.id || "new"}
            onSave={async (v) => {
              const data = {
                ...v,
                code: v.code.toUpperCase(),
                percent: +v.percent,
                minimum: Math.round(+v.minimum * 100),
                active: v.active === "yes",
              };
              if (edit.id) await api.put("/admin/coupons/" + edit.id, data);
              else await api.post("/admin/coupons", data);
              E(null);
              q.reload();
            }}
          >
            <Field
              label="Code"
              name="code"
              defaultValue={edit.code}
              pattern="[a-zA-Z0-9_\-]{3,32}"
            />
            <Field
              label="Discount (%)"
              name="percent"
              type="number"
              min="1"
              max="100"
              defaultValue={edit.percent}
            />
            <Field
              label="Minimum subtotal (₹)"
              name="minimum"
              type="number"
              step=".01"
              min="0"
              defaultValue={(edit.minimum || 0) / 100}
            />
            <Field
              label="Expiry date"
              name="expires"
              type="date"
              defaultValue={edit.expires}
            />
            <Field label="Status">
              <select
                name="active"
                defaultValue={edit.active === false ? "no" : "yes"}
              >
                <option value="yes">Active</option>
                <option value="no">Inactive</option>
              </select>
            </Field>
          </Form>
        </section>
      )}
      <Status query={q} />
      {q.data?.map((c) => (
        <div className="row" key={c.id}>
          <div>
            <strong>
              {c.code} · {c.percent}%
            </strong>
            <small>
              Minimum {money(c.minimum)} · expires {c.expires} ·{" "}
              {c.active ? "Active" : "Inactive"}
            </small>
          </div>
          <button onClick={() => E(c)}>Edit</button>
        </div>
      ))}
    </>
  );
}
