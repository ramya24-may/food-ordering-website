import React, { useState } from "react";
import {
  Link,
  useNavigate,
  useSearchParams,
  useParams,
} from "react-router-dom";
import {
  ArrowRight,
  Search,
  MapPin,
  Heart,
  Star,
  UtensilsCrossed,
} from "lucide-react";
import { useQuery, useShop } from "../state";
import { Action, DishCard, Heading, Pager, Qty, Status, Field } from "../ui";
import { api, money } from "../api";
export function SearchBox({ initial = "" }) {
  const [text, setText] = useState(initial),
    nav = useNavigate();
  return (
    <form
      className="searchbox"
      onSubmit={(e) => {
        e.preventDefault();
        nav("/menu?q=" + encodeURIComponent(text.trim()));
      }}
    >
      <Search size={19} />
      <input
        aria-label="Search dishes"
        value={text}
        placeholder="Search for a dish or craving"
        onChange={(e) => setText(e.target.value)}
      />
      <button aria-label="Submit search">
        <ArrowRight size={19} />
      </button>
    </form>
  );
}
export function Home() {
  const cats = useQuery("/categories"),
    picks = useQuery("/foods?sort=recommended&size=4"),
    best = useQuery("/foods?size=4"),
    offers = useQuery("/offers"),
    reviews = useQuery("/reviews");
  return (
    <main className="wrap home">
      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow">
            <span className="rule" /> NEIGHBOURHOOD KITCHEN
          </div>
          <h1>
            Good food.
            <br />
            <em>Close to home.</em>
          </h1>
          <p>
            Slow-cooked biryani, crisp dosas and kitchen favourites, delivered
            across Indiranagar.
          </p>
          <Link className="btn saffron" to="/menu">
            Explore the menu <ArrowRight size={17} />
          </Link>
        </div>
        <div className="hero-photo">
          <img
            src="/images/biryani.webp"
            alt="A plate of biryani with raita and curry on a dark stone table"
          />
          <div className="photo-label">
            <UtensilsCrossed size={16} /> From the biryani kitchen
          </div>
        </div>
      </section>
      <section>
        <Heading title="What are you craving?" link="Full menu" to="/menu" />
        <div className="browse-row">
          <div className="chips">
            <Status query={cats} />
            {cats.data?.map((c) => (
              <Link to={"/menu?category=" + c.id} key={c.id}>
                {c.name}
              </Link>
            ))}
          </div>
          <SearchBox />
        </div>
      </section>
      <section>
        <Heading
          title="The kitchen recommends"
          link="View all dishes"
          to="/menu?sort=recommended"
        />
        <Status query={picks} />
        <div className="grid dishes">
          {picks.data?.items.map((f) => (
            <DishCard key={f.id} food={f} />
          ))}
        </div>
      </section>
      <Status query={offers} />
      {offers.data?.length > 0 && (
        <section id="offers" className="offer">
          <div>
            <span className="eyebrow">KITCHEN OFFER</span>
            <h2>{offers.data[0].percent}% off your table favourites</h2>
            <p>
              On orders from {money(offers.data[0].minimum)}. Enter the code at
              checkout.
            </p>
          </div>
          <strong className="coupon-code">{offers.data[0].code}</strong>
        </section>
      )}
      <section>
        <Heading
          title="Most ordered"
          link="Browse bestsellers"
          to="/menu?sort=popular"
        />
        <Status query={best} />
        <div className="grid dishes">
          {best.data?.items.map((f) => (
            <DishCard key={f.id} food={f} />
          ))}
        </div>
      </section>
      <section>
        <Heading title="From our customers" />
        <Status query={reviews} />
        <div className="review-grid">
          {reviews.data?.items.slice(0, 3).map((r) => (
            <Review key={r.id} r={r} />
          ))}
        </div>
      </section>
    </main>
  );
}
function Review({ r }) {
  return (
    <article className="review">
      <span className="rating">
        <Star size={14} /> {r.stars} / 5
      </span>
      <blockquote>“{r.comment}”</blockquote>
      <strong>{r.author}</strong>
      <small>{r.dish}</small>
    </article>
  );
}
export function Menu() {
  const [params, setParams] = useSearchParams(),
    cats = useQuery("/categories");
  const update = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setParams(next, { replace: true });
  };
  const result = useQuery("/foods?" + params),
    page = Number(params.get("page")) || 1;
  return (
    <main className="wrap">
      <div className="eyebrow">CURRY LEAF KITCHEN</div>
      <h1>Explore the menu</h1>
      <div className="filters">
        <label className="searchbox">
          <Search size={18} />
          <input
            aria-label="Search menu"
            placeholder="Search dishes"
            value={params.get("q") || ""}
            onChange={(e) => update("q", e.target.value)}
          />
        </label>
        <select
          aria-label="Diet"
          value={params.get("veg") || ""}
          onChange={(e) => update("veg", e.target.value)}
        >
          <option value="">All dietary options</option>
          <option value="true">Vegetarian</option>
          <option value="false">Non-vegetarian</option>
        </select>
        <select
          aria-label="Sort menu"
          value={params.get("sort") || "popular"}
          onChange={(e) => update("sort", e.target.value)}
        >
          <option value="popular">Most popular</option>
          <option value="recommended">Kitchen recommends</option>
          <option value="low">Price: low to high</option>
          <option value="high">Price: high to low</option>
        </select>
      </div>
      <div className="chips">
        <button
          className={!params.get("category") ? "selected" : ""}
          onClick={() => update("category", "")}
        >
          All dishes
        </button>
        {cats.data?.map((c) => (
          <button
            className={
              String(c.id) === params.get("category") ? "selected" : ""
            }
            key={c.id}
            onClick={() => update("category", c.id)}
          >
            {c.name}
          </button>
        ))}
      </div>
      <Status query={cats} />
      <Status query={result} />
      {result.data && (
        <>
          <p className="quiet">{result.data.total} dishes</p>
          <div className="grid dishes">
            {result.data.items.map((f) => (
              <DishCard key={f.id} food={f} />
            ))}
          </div>
          {!result.data.items.length && (
            <p>
              No matches.{" "}
              <button onClick={() => setParams({})}>Clear filters</button>
            </p>
          )}
          <Pager
            page={page}
            total={result.data.total}
            size={12}
            onPage={(n) => update("page", n)}
          />
        </>
      )}
    </main>
  );
}
export function Detail() {
  const { id } = useParams(),
    f = useQuery("/foods/" + id),
    [page, setPage] = useState(1),
    reviews = useQuery("/reviews?food_id=" + id + "&page=" + page),
    { user, need, add, notify } = useShop(),
    fav = useQuery(user ? "/me/favourites" : null),
    [qty, setQty] = useState(1);
  const saved = fav.data?.some((x) => x.id === Number(id)),
    food = f.data;
  return (
    <main className="wrap">
      <Link className="back" to="/menu">
        ← Back to menu
      </Link>
      <Status query={f} />
      {food && (
        <>
          <div className="detail">
            <img src={food.image} alt={food.name} />
            <div>
              <span className="eyebrow">{food.category}</span>
              <h1>{food.name}</h1>
              <p>{food.description}</p>
              <p>
                <i className={"diet " + (food.veg ? "" : "meat")} />{" "}
                {food.veg ? "Vegetarian" : "Non-vegetarian"} ·{" "}
                {food.available ? "Available" : "Sold out"} ·{" "}
                {food.rating || "New"} ★ ({food.reviews})
              </p>
              <h2>{money(food.price)}</h2>
              <div className="actions">
                <Qty value={qty} onChange={setQty} />
                <Action
                  className="primary"
                  disabled={!food.available}
                  onClick={() => add(food, qty)}
                >
                  Add to bag
                </Action>
                <Action
                  aria-label={saved ? "Remove favourite" : "Save favourite"}
                  onClick={async () => {
                    if (!need()) return;
                    await api[saved ? "delete" : "put"]("/me/favourites/" + id);
                    fav.reload();
                    notify(saved ? "Favourite removed" : "Saved to favourites");
                  }}
                >
                  <Heart size={18} fill={saved ? "currentColor" : "none"} />
                </Action>
              </div>
            </div>
          </div>
          <Heading title="Customer reviews" />
          <Status query={reviews} />
          <div className="review-grid">
            {reviews.data?.items.map((r) => (
              <Review key={r.id} r={r} />
            ))}
          </div>
          {reviews.data?.total === 0 && <p>No reviews yet.</p>}
          <Pager
            page={page}
            total={reviews.data?.total || 0}
            size={6}
            onPage={setPage}
          />
          {user && (
            <ReviewForm
              id={id}
              done={() => {
                reviews.reload();
                f.reload();
              }}
            />
          )}
        </>
      )}
    </main>
  );
}
function ReviewForm({ id, done }) {
  const [stars, S] = useState(5),
    [comment, C] = useState(""),
    { notify } = useShop();
  return (
    <div className="panel narrow">
      <h3>Review your purchase</h3>
      <p>Available after delivery. Submitting again updates your review.</p>
      <Field label="Rating">
        <select value={stars} onChange={(e) => S(+e.target.value)}>
          {[5, 4, 3, 2, 1].map((x) => (
            <option key={x} value={x}>
              {x} stars
            </option>
          ))}
        </select>
      </Field>
      <Field label="Your review">
        <textarea
          value={comment}
          maxLength={800}
          onChange={(e) => C(e.target.value)}
        />
      </Field>
      <Action
        disabled={comment.trim().length < 4}
        onClick={async () => {
          await api.put("/foods/" + id + "/review", { stars, comment });
          C("");
          done();
          notify("Review saved");
        }}
      >
        Save review
      </Action>
    </div>
  );
}
