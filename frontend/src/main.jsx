import "@fontsource/dm-sans/latin-400.css";
import "@fontsource/dm-sans/latin-600.css";
import "@fontsource/instrument-serif/latin-400.css";
import "@fontsource/instrument-serif/latin-400-italic.css";
import React, { useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import {
  MapPin,
  ShoppingBag,
  UserRound,
  LogOut,
  MessageCircle,
} from "lucide-react";
import { Home, Menu, Detail } from "./pages/Menu";
import { Auth, Profile } from "./pages/Account";
import { Cart, Checkout, Orders } from "./pages/Orders";
import { Admin } from "./pages/Admin";
import { Shop, Guard, useShop } from "./state";
import { Action, Brand, Empty } from "./ui";
import "./style.css";
function Layout() {
  const { user, cart, logout } = useShop(),
    loc = useLocation();
  useEffect(() => {
    if (loc.hash) {
      const timer = setTimeout(
        () =>
          document
            .querySelector(loc.hash === "#offers" ? "#offers" : "footer")
            ?.scrollIntoView(),
        300,
      );
      return () => clearTimeout(timer);
    }
    window.scrollTo(0, 0);
  }, [loc.pathname, loc.hash]);
  return (
    <>
      <a className="skip" href="#content">
        Skip to content
      </a>
      <header>
        <div className="header-in">
          <Brand />
          <nav>
            <NavLink to="/" end>
              Home
            </NavLink>
            <NavLink to="/menu">Menu</NavLink>
            <NavLink to="/orders">My orders</NavLink>
            {user?.role === "admin" && <NavLink to="/admin">Admin</NavLink>}
          </nav>
          <div className="header-right">
            <span className="location">
              <MapPin size={15} /> Indiranagar, Bengaluru
            </span>
            <Link
              className="account-link"
              to={user ? "/profile" : "/login"}
              aria-label={user ? "My account" : "Sign in"}
            >
              <UserRound size={18} />
              <span>{user ? user.name.split(" ")[0] : "Sign in"}</span>
            </Link>
            <Link className="bag" to="/cart">
              <ShoppingBag size={17} /> Bag{" "}
              <b>{cart?.items.reduce((n, i) => n + i.quantity, 0) || 0}</b>
            </Link>
          </div>
        </div>
      </header>
      <div id="content" tabIndex="-1">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/menu" element={<Menu />} />
          <Route path="/dish/:id" element={<Detail key={loc.pathname} />} />
          <Route path="/login" element={<Auth key="login" />} />
          <Route path="/register" element={<Auth key="register" register />} />
          {[
            ["/cart", <Cart />],
            ["/checkout", <Checkout />],
            ["/orders", <Orders />],
            ["/profile", <Profile />],
          ].map(([path, element]) => (
            <Route key={path} path={path} element={<Guard>{element}</Guard>} />
          ))}
          <Route
            path="/admin/:tab?"
            element={
              <Guard admin>
                <Admin />
              </Guard>
            }
          />
          <Route
            path="*"
            element={
              <Empty
                title="Page not found"
                text="Return to the menu to continue."
              />
            }
          />
        </Routes>
      </div>
      <footer>
        <div className="wrap footer-grid">
          <div>
            <Brand />
            <p>A neighbourhood kitchen in Indiranagar, Bengaluru.</p>
          </div>
          <div>
            <b>Kitchen</b>
            <Link to="/menu">Explore menu</Link>
            <Link to="/orders">My orders</Link>
            <Link to="/profile">My account</Link>
            {user && (
              <Action onClick={logout}>
                Sign out <LogOut size={14} />
              </Action>
            )}
          </div>
          <div>
            <b>Contact</b>
            <span>
              12 Sample Lane, Indiranagar
              <br />
              Bengaluru, Karnataka 560038
            </span>
            <a href="mailto:kitchen@curryleaf.example">
              kitchen@curryleaf.example
            </a>
            <a
              href={
                "https://wa.me/?text=" +
                encodeURIComponent(
                  "Curry Leaf Kitchen " + window.location.origin,
                )
              }
              target="_blank"
              rel="noreferrer"
            >
              <MessageCircle size={15} /> Share on WhatsApp
            </a>
          </div>
        </div>
        <div className="wrap fine">
          Curry Leaf Kitchen · Portfolio demonstration{" "}
          <a href="/photo-credits.html">Photography credits</a>
        </div>
      </footer>
    </>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Shop>
      <Layout />
    </Shop>
  </BrowserRouter>,
);
