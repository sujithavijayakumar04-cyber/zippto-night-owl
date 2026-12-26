-- 1. Raw rows, with every timestamp converted to IST (legacy_pos rows are UTC = IST - 5h30m)
CREATE OR REPLACE TABLE raw AS
SELECT *, CASE WHEN source_system='legacy_pos'
    THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
    ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts
FROM read_csv('raw/orders.csv', all_varchar=true);

-- 2. Remove test orders, keep one row per order_id, fix city spellings
CREATE OR REPLACE TABLE dedup AS
SELECT order_id, customer_id, store_id, status, ts,
  CASE WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
       WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
       WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
       WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city,
  gmv::DOUBLE AS gmv, discount::DOUBLE AS discount, delivery_fee::DOUBLE AS delivery_fee,
  promised_minutes::DOUBLE AS promised, delivered_minutes::DOUBLE AS delivered
FROM raw WHERE is_test='False'
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system)=1;

-- 3. One row per delivered order, refunds attached to the ORIGINAL order (so they keep its time)
CREATE OR REPLACE TABLE orders AS
WITH ref AS (SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refunded
             FROM dedup WHERE status='REFUNDED' GROUP BY 1)
SELECT o.* EXCLUDE(status), coalesce(r.refunded,0) AS refunded,
  CASE WHEN hour(o.ts)<4 THEN 'Night' ELSE 'Day' END AS period,
  o.ts >= TIMESTAMP '2026-09-28' AS since_launch,
  e.experiment_group AS grp, c.rider_cost_per_order AS rider_cost,
  0.22*(o.gmv-o.discount)+o.delivery_fee AS net_revenue
FROM dedup o LEFT JOIN ref r USING(order_id)
LEFT JOIN read_csv('raw/experiment_assignment.csv') e USING(customer_id)
JOIN read_csv('data/cost_rider_by_hour.csv') c ON c.hour=hour(o.ts)
WHERE o.status='DELIVERED';

-- 4. Night store cost: every night-enabled store, every night, even with zero orders
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d::DATE AS night, 2300.0::DOUBLE AS cost
FROM read_csv('raw/stores.csv') s,
     range(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-23', INTERVAL 1 DAY) t(d)
WHERE s.night_enabled;
