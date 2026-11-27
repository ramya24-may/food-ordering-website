import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, message } from "../api";
import { useShop, useQuery } from "../state";
import { Action, Field, Status, DishCard } from "../ui";
export function Form({
  onSave,
  children,
  button = "Save changes",
  className = "",
}) {
  const [busy, B] = useState(false),
    [error, E] = useState("");
  return (
    <form
      className={"form " + className}
      onSubmit={async (e) => {
        e.preventDefault();
        if (busy) return;
        const form = e.currentTarget;
        E("");
        B(true);
        try {
          await onSave(Object.fromEntries(new FormData(form)), form);
        } catch (err) {
          E(message(err));
        } finally {
          B(false);
        }
      }}
    >
      {children}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button className="primary" disabled={busy}>
        {busy ? "Please wait…" : button}
      </button>
    </form>
  );
}
export function Auth({ register = false }) {
  const { signIn } = useShop(),
    nav = useNavigate(),
    loc = useLocation();
  return (
    <main className="wrap auth">
      <div className="auth-art">
        <img src="/images/masala_dosa.webp" alt="Freshly made masala dosa" />
      </div>
      <div>
        <span className="eyebrow">CURRY LEAF ACCOUNT</span>
        <h1>{register ? "Join the table" : "Welcome back"}</h1>
        <Form
          button={register ? "Create account" : "Sign in"}
          onSave={async (values) => {
            const { data } = await api.post(
              "/auth/" + (register ? "register" : "login"),
              values,
            );
            signIn(data);
            nav(
              loc.state?.from ||
                (data.user.role === "admin" ? "/admin" : "/menu"),
              { replace: true },
            );
          }}
        >
          {register && (
            <Field
              name="name"
              label="Full name"
              autoComplete="name"
              minLength={2}
              maxLength={80}
            />
          )}
          <Field
            label="Email address"
            name="email"
            type="email"
            autoComplete="email"
          />
          <Field
            label="Password"
            type="password"
            name="password"
            autoComplete={register ? "new-password" : "current-password"}
            minLength={register ? 10 : 1}
            maxLength={128}
          />
        </Form>
        <p>
          {register ? "Already registered?" : "New to Curry Leaf?"}{" "}
          <Link
            className="text-link"
            to={register ? "/login" : "/register"}
            state={loc.state}
          >
            {register ? "Sign in" : "Create an account"}
          </Link>
        </p>
      </div>
    </main>
  );
}
export function Profile() {
  const { user, setUser, notify, clear } = useShop(),
    nav = useNavigate(),
    addresses = useQuery("/me/addresses"),
    fav = useQuery("/me/favourites");
  return (
    <main className="wrap">
      <span className="eyebrow">YOUR ACCOUNT</span>
      <h1>{user.name}</h1>
      <div className="account-grid">
        <section className="panel">
          <h2>Personal information</h2>
          <Form
            onSave={async (v) => {
              setUser((await api.patch("/me", v)).data);
              notify("Profile updated");
            }}
          >
            <Field
              name="name"
              label="Name"
              defaultValue={user.name}
              minLength={2}
            />
            <Field
              name="email"
              label="Email"
              type="email"
              defaultValue={user.email}
            />
          </Form>
          <Link className="text-link" to="/orders">
            View order history →
          </Link>
        </section>
        <section className="panel">
          <h2>Account settings</h2>
          <Form
            button="Change password"
            onSave={async (v) => {
              await api.put("/me/password", v);
              clear();
              notify("Password changed. Sign in again.");
              nav("/login");
            }}
          >
            <Field
              name="current"
              label="Current password"
              type="password"
              autoComplete="current-password"
            />
            <Field
              name="new"
              label="New password (10+ characters)"
              type="password"
              minLength={10}
              autoComplete="new-password"
            />
          </Form>
        </section>
        <section className="panel">
          <h2>Delivery addresses</h2>
          <Status query={addresses} />
          {addresses.data?.map((a) => (
            <div className="row" key={a.id}>
              <div>
                <strong>{a.label}</strong>
                <p>
                  {a.address}
                  <br />
                  {a.phone}
                </p>
              </div>
              <Action
                onClick={async () => {
                  if (!confirm("Remove this saved address?")) return;
                  await api.delete("/me/addresses/" + a.id);
                  addresses.reload();
                }}
              >
                Remove
              </Action>
            </div>
          ))}
          <Form
            button="Save address"
            onSave={async (v, form) => {
              await api.post("/me/addresses", v);
              form.reset();
              addresses.reload();
              notify("Address saved");
            }}
          >
            <Field
              label="Address label"
              name="label"
              placeholder="Home or work"
              minLength={2}
              maxLength={40}
            />
            <Field
              label="Full address and PIN code"
              name="address"
              minLength={8}
              maxLength={400}
            />
            <Field
              label="Phone"
              name="phone"
              type="tel"
              minLength={8}
              maxLength={18}
            />
          </Form>
        </section>
      </div>
      <h2>Favourite dishes</h2>
      <Status query={fav} />
      {fav.data?.length === 0 && (
        <p>Save a dish using the heart on its menu page.</p>
      )}
      <div className="grid dishes">
        {fav.data?.map((f) => (
          <DishCard key={f.id} food={f} />
        ))}
      </div>
    </main>
  );
}
