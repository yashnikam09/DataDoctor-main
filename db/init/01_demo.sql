CREATE TABLE customers (
  id SERIAL PRIMARY KEY,
  email TEXT NOT NULL,
  full_name TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  country_code VARCHAR(2)
);

CREATE TABLE products (
  id SERIAL PRIMARY KEY,
  sku TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  unit_price NUMERIC(12,2) NOT NULL,
  category TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE orders (
  id SERIAL PRIMARY KEY,
  customer_id INTEGER REFERENCES customers(id),
  status TEXT,
  total_amount NUMERIC(12,2) NOT NULL,
  order_date TIMESTAMPTZ NOT NULL,
  currency VARCHAR(3) NOT NULL DEFAULT 'USD'
);

CREATE TABLE order_items (
  id SERIAL PRIMARY KEY,
  order_id INTEGER REFERENCES orders(id),
  product_id INTEGER REFERENCES products(id),
  quantity INTEGER NOT NULL,
  unit_price NUMERIC(12,2) NOT NULL
);

CREATE TABLE payments (
  id SERIAL PRIMARY KEY,
  order_id INTEGER REFERENCES orders(id),
  payment_method TEXT,
  payment_status TEXT,
  paid_at TIMESTAMPTZ
);

CREATE TABLE inventory_snapshots (
  id SERIAL PRIMARY KEY,
  product_id INTEGER REFERENCES products(id),
  quantity_on_hand INTEGER NOT NULL,
  recorded_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE support_tickets (
  id SERIAL PRIMARY KEY,
  customer_email TEXT,
  subject TEXT,
  opened_at TIMESTAMPTZ NOT NULL
);

INSERT INTO customers (email, full_name, created_at, country_code) VALUES
  ('maya@example.com', 'Maya Patel', now() - interval '120 days', 'IN'),
  ('alex@example.com', 'Alex Morgan', now() - interval '90 days', 'US'),
  ('sam@example.com', 'Sam Lee', now() - interval '60 days', 'GB'),
  ('maya@example.com', 'Maya P.', now() - interval '3 days', 'IN');

INSERT INTO products (sku, name, unit_price, category) VALUES
  ('DD-001', 'Data Notebook', 29.00, 'Stationery'),
  ('DD-002', 'Schema Mug', 18.50, 'Accessories'),
  ('DD-003', 'Quality Hoodie', 64.00, 'Apparel');

INSERT INTO orders (customer_id, status, total_amount, order_date, currency) VALUES
  (1, 'completed', 29.00, now() - interval '4 days', 'USD'),
  (2, 'completed', 82.50, now() - interval '10 days', 'USD'),
  (3, 'pending', 64.00, now() - interval '12 days', 'USD'),
  (1, 'cancelled', 18.50, now() - interval '18 days', 'USD'),
  (2, NULL, 29.00, now() - interval '22 days', 'USD'),
  (3, 'completed', 128.00, now() - interval '40 days', 'USD'),
  (1, NULL, 64.00, now() - interval '45 days', 'USD'),
  (2, 'completed', 18.50, now() - interval '70 days', 'USD');

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, CASE WHEN o.id % 3 = 0 THEN 3 WHEN o.id % 2 = 0 THEN 2 ELSE 1 END, 1, o.total_amount
FROM orders o;

INSERT INTO payments (order_id, payment_method, payment_status, paid_at)
SELECT id, 'card', CASE WHEN status = 'completed' THEN 'paid' ELSE 'unpaid' END,
       CASE WHEN status = 'completed' THEN order_date + interval '2 minutes' ELSE NULL END
FROM orders;

INSERT INTO inventory_snapshots (product_id, quantity_on_hand, recorded_at) VALUES
  (1, 120, now() - interval '2 days'), (2, 47, now() - interval '2 days'),
  (3, 6, now() - interval '190 days');

INSERT INTO support_tickets (customer_email, subject, opened_at) VALUES
  ('maya@example.com', 'Where is my order?', now() - interval '5 days'),
  ('unknown@example.com', 'Refund request', now() - interval '2 days');

COMMENT ON TABLE orders IS 'Customer purchase orders.';
COMMENT ON COLUMN orders.customer_id IS 'Customer who placed the order.';
COMMENT ON COLUMN orders.total_amount IS 'Order monetary total before any downstream adjustments.';
