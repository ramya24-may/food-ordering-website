import React, {
  createContext,
  useContext,
  useEffect,
  useState,
  useRef,
} from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { api, message } from "./api";
const Context = createContext(null);
export const useShop = () => useContext(Context);
export function Shop({ children }) {
  const [user, setUser] = useState(null),
    [ready, setReady] = useState(false),
    [cart, setCart] = useState(null),
    [notice, setNotice] = useState("");
  const timer = useRef(),
    navigate = useNavigate(),
    loc = useLocation();
  const notify = (text) => {
    setNotice(text);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setNotice(""), 4500);
  };
  function clear() {
    sessionStorage.removeItem("leaf.session");
    sessionStorage.removeItem("leaf.coupon");
    setUser(null);
    setCart(null);
  }
  useEffect(() => {
    const id = api.interceptors.response.use(
      (r) => r,
      (e) => {
        if (
          e.response?.status === 401 &&
          sessionStorage.getItem("leaf.session")
        )
          clear();
        return Promise.reject(e);
      },
    );
    if (sessionStorage.getItem("leaf.session"))
      api
        .get("/me")
        .then((r) => setUser(r.data))
        .catch((e) => notify(message(e)))
        .finally(() => setReady(true));
    else setReady(true);
    return () => api.interceptors.response.eject(id);
  }, []);
  useEffect(() => {
    let live = true;
    if (user)
      api
        .get("/cart")
        .then((r) => {
          if (live) setCart(r.data);
        })
        .catch((e) => notify(message(e)));
    return () => {
      live = false;
    };
  }, [user?.id]);
  function need() {
    if (user) return true;
    navigate("/login", { state: { from: loc.pathname + loc.search } });
    return false;
  }
  function signIn(data) {
    sessionStorage.setItem("leaf.session", data.token);
    setUser(data.user);
  }
  async function logout() {
    await api.post("/auth/logout");
    clear();
    navigate("/");
  }
  async function setQty(id, qty) {
    const { data } = await api.put("/cart/" + id, { quantity: qty });
    setCart(data);
    return data;
  }
  async function add(food, amount = 1) {
    if (!need()) return;
    const current = await api.get("/cart");
    const qty =
      current.data.items.find((i) => i.food_id === food.id)?.quantity || 0;
    await setQty(food.id, qty + amount);
    notify(food.name + " added to your bag");
  }
  return (
    <Context.Provider
      value={{
        user,
        setUser,
        ready,
        cart,
        setCart,
        notify,
        need,
        clear,
        signIn,
        logout,
        setQty,
        add,
      }}
    >
      {children}
      {notice && (
        <div className="toast" role="status">
          {notice}
        </div>
      )}
    </Context.Provider>
  );
}
export function Guard({ children, admin = false }) {
  const { user, ready } = useShop(),
    loc = useLocation();
  if (!ready) return <p className="wrap">Opening your account…</p>;
  if (!user)
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: loc.pathname + loc.search }}
      />
    );
  if (admin && user.role !== "admin") return <Navigate to="/" replace />;
  return children;
}
export function useQuery(path) {
  const [result, setResult] = useState({
      data: null,
      error: "",
      loading: true,
    }),
    [rev, setRev] = useState(0);
  useEffect(() => {
    let live = true;
    setResult({ data: null, error: "", loading: true });
    if (path)
      api
        .get(path)
        .then((r) => {
          if (live) setResult({ data: r.data, error: "", loading: false });
        })
        .catch((e) => {
          if (live)
            setResult({ data: null, error: message(e), loading: false });
        });
    else setResult({ data: null, error: "", loading: false });
    return () => {
      live = false;
    };
  }, [path, rev]);
  return { ...result, reload: () => setRev((x) => x + 1) };
}
