import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Leaf, Plus, Star, ArrowRight, Minus } from "lucide-react";
import { money, message } from "./api";
import { useShop } from "./state";
export function Brand() {
  return (
    <Link className="brand" to="/">
      <span className="mark">
        <Leaf size={24} />
      </span>
      Curry Leaf<span className="brand-sub">KITCHEN</span>
    </Link>
  );
}
export function Action({ onClick, children, ...props }) {
  const [pending, setPending] = useState(false),
    { notify } = useShop();
  return (
    <button
      type="button"
      {...props}
      aria-busy={pending}
      disabled={pending || props.disabled}
      onClick={async () => {
        setPending(true);
        try {
          await onClick();
        } catch (e) {
          notify(message(e));
        } finally {
          setPending(false);
        }
      }}
    >
      {children}
    </button>
  );
}
export function Status({ query }) {
  return query.loading ? (
    <p role="status" className="quiet">
      Loading…
    </p>
  ) : query.error ? (
    <div className="error" role="alert">
      {query.error} <button onClick={query.reload}>Retry</button>
    </div>
  ) : null;
}
export function Pager({ page, total, size, onPage }) {
  return (
    total > size && (
      <div className="pager">
        <button disabled={page === 1} onClick={() => onPage(page - 1)}>
          Previous
        </button>
        <span>
          {page} / {Math.ceil(total / size)}
        </span>
        <button
          disabled={page * size >= total}
          onClick={() => onPage(page + 1)}
        >
          Next
        </button>
      </div>
    )
  );
}
export function Field({ label, children, ...props }) {
  return (
    <label className="field">
      {label}
      {children || <input required {...props} />}
    </label>
  );
}
export function Qty({ value, onChange }) {
  return (
    <div className="qty">
      <Action
        aria-label="Decrease quantity"
        disabled={value <= 1}
        onClick={() => onChange(value - 1)}
      >
        <Minus size={15} />
      </Action>
      <span>{value}</span>
      <Action
        aria-label="Increase quantity"
        disabled={value >= 20}
        onClick={() => onChange(value + 1)}
      >
        <Plus size={15} />
      </Action>
    </div>
  );
}
export function DishCard({ food }) {
  const { add } = useShop();
  return (
    <article className="dish">
      <Link to={"/dish/" + food.id} className="dish-photo">
        <img loading="lazy" src={food.image} alt={food.name} />
      </Link>
      <div className="dish-line">
        <span className="tiny">
          <i className={"diet " + (food.veg ? "" : "meat")} />
          {food.category}
        </span>
        <span className="rating">
          <Star size={13} />
          {food.rating?.toFixed(1) || "New"}
        </span>
      </div>
      <Link to={"/dish/" + food.id}>
        <h3>{food.name}</h3>
      </Link>
      <p>{food.description}</p>
      <div className="dish-line">
        <strong>{money(food.price)}</strong>
        <Action
          className="add"
          disabled={!food.available}
          onClick={() => add(food)}
        >
          {food.available ? (
            <>
              <Plus size={15} /> Add
            </>
          ) : (
            "Sold out"
          )}
        </Action>
      </div>
    </article>
  );
}
export function Heading({ title, link, to }) {
  return (
    <div className="section-head">
      <h2>{title}</h2>
      {to && (
        <Link className="text-link" to={to}>
          {link} <ArrowRight size={16} />
        </Link>
      )}
    </div>
  );
}
export function Totals({ data }) {
  return (
    <dl className="totals">
      {[
        ["Subtotal", data.subtotal],
        ["Delivery", data.delivery],
        ["Coupon discount", -data.discount],
        ["Total", data.total],
      ].map(([label, n]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{money(n)}</dd>
        </div>
      ))}
    </dl>
  );
}
export function Empty({ title, text }) {
  return (
    <div className="empty">
      <Leaf />
      <h2>{title}</h2>
      <p>{text}</p>
      <Link className="btn primary" to="/menu">
        Explore menu <ArrowRight size={16} />
      </Link>
    </div>
  );
}
