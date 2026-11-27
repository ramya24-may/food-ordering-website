import axios from "axios";
export const api = axios.create({ baseURL: "/api", timeout: 20000 });
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("leaf.session");
  if (token) config.headers.Authorization = "Bearer " + token;
  return config;
});
export function message(error) {
  const detail = error?.response?.data?.detail;
  if (Array.isArray(detail))
    return detail
      .map((x) => x.loc.slice(1).join(" ") + ": " + x.msg)
      .join(". ");
  return detail || error?.message || "Something went wrong. Please retry.";
}
export const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: value % 100 ? 2 : 0,
  }).format(value / 100);
export const imageUrl = (path) => path;
