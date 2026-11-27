# Curry Leaf Kitchen

A full-stack restaurant ordering application for a fictional neighbourhood kitchen in Bengaluru. Customers order from a database-backed menu. Kitchen staff maintain dishes, fulfil orders and track delivered revenue. The React client and the FastAPI service use the same REST API available to Postman.

## Run the demo on Windows, macOS or Linux

Install Python 3.12 and Docker with Docker Compose v2. Extract the ZIP and open a terminal in the CurryLeaf directory containing compose.yaml. Start Docker Desktop first if you use it.

```sh
python setup_local.py
docker compose up -d --build --wait
docker compose exec api python -m app.seed --demo
```

On Windows, use `py -3.12 setup_local.py` if the Python command is named `py`. On macOS/Linux use `python3` if needed. The setup script generates a private JWT signing key and database password and preserves an existing .env. The first build downloads dependencies. The seed command loads 32 dishes across seven categories, a coupon, customers, sample delivered orders and reviews. Run it once after starting the containers.

Open **http://localhost:8080**. Interactive API documentation is at **http://localhost:8080/docs**. Import the included **docs/openapi.json** or **http://localhost:8080/openapi.json** into Postman for the full endpoint collection.

| Demo account | Email | Password |
| --- | --- | --- |
| Customer | customer@curryleaf.example | CustomerDemo!24 |
| Administrator | admin@curryleaf.example | KitchenDemo!24 |

These published credentials are for local demonstrations. Production setup uses a separate interactive admin command. Restaurant contact details, customer identities, sales and reviews in the seed dataset are fictional.

**Stop or restart.** Run `docker compose stop` and `docker compose start`. The PostgreSQL and upload volumes persist between runs. Use `docker compose logs api` if startup fails. PostgreSQL requires a free local port 5432 and the web server requires 8080.

## Run frontend and backend separately

Use Python 3.12, Node.js 22 with npm, and PostgreSQL 16. Start in the extracted project root. The following commands use Docker solely to run PostgreSQL. To use an existing PostgreSQL server instead, create an empty database owned by your application user and set DATABASE_URL in .env to its SQLAlchemy connection URL.

```sh
python setup_local.py
docker compose up -d db --wait
cd backend
python -m venv .venv
```

Activate the virtual environment with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS/Linux. Then run:

```sh
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m app.seed --demo
python -m uvicorn app.main:app --reload --port 8000
```

Open a second terminal in the project root.

```sh
cd frontend
npm ci
npm run dev
```

Open **http://localhost:5173**. Swagger UI is at **http://localhost:8000/docs**. Vite proxies /api and /uploads to the API. Set BACKEND_URL before starting Vite to use another API host. Restart Vite after changing the proxy target.

## Demonstrate an order

1. Sign in as the customer. Open a dish, select a quantity and add it to the bag. A customer's bag persists in PostgreSQL.
2. Try a ₹329 Hyderabadi dum biryani and apply LEAF15. With the seeded prices the ₹49.35 discount and ₹35 delivery fee give a total of **₹314.65**. Subtotals of ₹499 or more qualify for free delivery.
3. Choose a saved address or enter a new one, select cash on delivery, and place the order. Open its receipt under My orders. A pending cash order can be cancelled.
4. In a second browser profile or private window, sign in as admin. Open Orders in the management dashboard and advance the order through Confirmed, Preparing, Out for Delivery and Delivered. Each transition requires a staff action. Cash is recorded as paid at delivery.
5. Refresh the customer's order status, review the delivered dish, or reorder at current prices. Try updating the dish price as admin and reopening the original receipt to see the stored price snapshot.
6. Try editing a coupon, uploading a dish photo, disabling a customer, or changing availability. Use the dashboard to inspect recent orders, delivered revenue and sales by dish.

## Payment testing

Cash works immediately. To exercise hosted Razorpay Test Mode, add your own test key ID and secret to the root .env and enable automatic payment capture in the Razorpay test dashboard. Only a key ID starting with rzp_test_ enables the online option. Keep the secret on the server. Restart the native API or run `docker compose up -d --force-recreate api` to load the new environment.

Select Razorpay at checkout and complete the provider's hosted checkout using a supported test payment method. The API creates the gateway order using the saved INR total, verifies the checkout HMAC using the stored gateway order ID, then fetches the provider payment and checks order ID, currency, amount and captured status. An authorized-only payment remains awaiting capture. Use **Check payment** under My orders to reconcile a captured payment if the browser callback was interrupted. Use **Complete payment** to resume an unfinished checkout. Fulfilment is blocked until capture.

Online cancellation is available before a gateway order is opened. Once opened, the customer can resume payment or check capture status. The application does not process refunds. Automated gateway tests use controlled provider responses. A hosted sandbox transaction requires your test account. See the [Razorpay integration guide](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/).

## Architecture and data flow

| Directory | Contents |
| --- | --- |
| frontend/src | React Router pages, Axios client, account/cart state, responsive styles and Razorpay Checkout integration |
| frontend/public | Local WebP food photographs and their source credits |
| backend/app/routes | Account, menu, cart, order, payment and admin endpoints |
| backend/app/services | Pricing, catalog aggregation, order transitions and gateway verification |
| backend/app | SQLAlchemy models, Pydantic input schemas, authentication, seed data and administrator provisioning |
| backend/migrations | Versioned Alembic schema and upgrade/downgrade operations |
| backend/tests | pytest integration tests with SQLite or an isolated PostgreSQL schema |

Amounts use integer paise. An authenticated user's row lock serializes checkout and cart writes on PostgreSQL. A per-user request key prevents repeat submissions from creating a second order for the same checkout attempt. Creating the order, storing its item snapshots, recording coupon usage, and emptying the cart share one transaction. Orders preserve delivery/contact details as entered at checkout. Archiving a food item keeps historical references intact.

Order items link dishes to orders. Each order has one payment and optionally one coupon usage record. Favourites, addresses and cart items belong to users. Reviews require a delivered purchase and are unique per customer and dish. JWTs expire after two hours. Password changes, logout and administrative account changes invalidate prior tokens. The browser keeps its bearer token in session storage.

**API authentication.** POST JSON with email and password to /api/auth/login. Use the returned token as a Bearer token in Postman or Swagger. Registration creates a customer. Operations under /api/admin require the administrator role. The generated OpenAPI document lists accepted fields and HTTP methods. API errors return a detail message or field-validation list.

## Tests and build

From backend with the Python environment active, run `python -m pytest -q`. By default the suite migrates a fresh temporary SQLite database. For PostgreSQL coverage, set TEST_DATABASE_URL to a dedicated PostgreSQL database URL and run the same command. The test role needs CREATE SCHEMA permission. The suite creates and removes its own schema. Within Docker the fast suite runs with `docker compose exec api python -m pytest -q`.

Coverage includes registration, login, token invalidation, permissions, menu search/filtering, cart totals, coupons, checkout retries, price snapshots, order ownership and status transitions, reviews, profiles, image upload, customer administration, and payment verification/reconciliation. To build the optimized frontend run `npm ci` followed by `npm run build` in frontend.

## Deployment

1. Provision PostgreSQL and a persistent volume for food uploads. Set DATABASE_URL to the production database URL, including the TLS mode required by the provider. Use a URL-encoded password when needed.
2. Set APP_ENV=production, a unique high-entropy JWT_SECRET, CORS_ORIGINS to the exact public frontend origin, and UPLOAD_DIR to the API's writable persistent upload directory. Supply values through a hosting secret manager. Keep .env outside version control. The shipped Compose configuration binds ports to loopback for local use.
3. Build the backend Dockerfile. Run `alembic upgrade head` once as a release step. Use `python -m app.seed` for the sample menu without demo accounts, then `python -m app.create_admin` in a trusted interactive terminal. Start `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
4. Build the frontend Dockerfile and serve it behind HTTPS. Its Nginx configuration expects the backend hostname api on port 8000. For separate managed services, point the reverse proxy at the actual backend and route /api, /uploads, /docs and /openapi.json there. Serve static files from frontend/dist and fall back to index.html for React routes. Use the same public origin for the frontend and proxied routes.
5. Verify /api/health, logins, uploaded images, checkout and the admin dashboard in the target environment. Back up the database and uploaded media together. Replace fictional contact details before public use. The payment integration is intentionally scoped to test mode.

## Photo attribution

See frontend/public/photo-credits.html, also linked in the site footer. Photographs have been resized and converted to WebP. Ingredient variants may share a representative dish photograph.
