import { api } from "./api";
let loading;
function loadCheckout() {
  if (window.Razorpay) return Promise.resolve();
  if (!loading)
    loading = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.onload = resolve;
      script.onerror = () => {
        loading = null;
        script.remove();
        reject(new Error("Checkout could not load. Please retry."));
      };
      document.head.appendChild(script);
    });
  return loading;
}
export async function pay(order) {
  const checked = (await api.post("/payments/" + order.id + "/refresh")).data;
  if (checked.payment_status === "Paid") return;
  await loadCheckout();
  const intent = (await api.post("/payments/" + order.id + "/intent")).data;
  return new Promise((resolve, reject) => {
    const checkout = new window.Razorpay({
      ...intent,
      name: "Curry Leaf Kitchen",
      description: "Order #" + order.id,
      prefill: { name: order.recipient, contact: order.phone },
      theme: { color: "#254534" },
      modal: {
        ondismiss: () =>
          reject(
            new Error(
              "Checkout closed. You can resume payment from your orders.",
            ),
          ),
      },
      handler: async (response) => {
        try {
          await api.post("/payments/" + order.id + "/verify", {
            payment_id: response.razorpay_payment_id,
            signature: response.razorpay_signature,
          });
          resolve();
        } catch (e) {
          reject(e);
        }
      },
    });
    checkout.open();
  });
}
