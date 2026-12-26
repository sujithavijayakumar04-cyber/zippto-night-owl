-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refunded),2) AS net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg((period='Night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1;
-- Q5
SELECT period, round(100*avg((delivered<=promised)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1;
-- Q6
WITH m AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-7) v FROM orders WHERE since_launch GROUP BY 1)
SELECT period, round((v - CASE WHEN period='Night' THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM m;
-- Q7
WITH m AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-7) v FROM orders WHERE since_launch AND period='Night' GROUP BY 1),
     f AS (SELECT city, sum(cost) c FROM store_nights GROUP BY 1)
SELECT city, round((v-c)/n,2) AS night_cm_per_order FROM m JOIN f USING(city) ORDER BY 2;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='Night' GROUP BY 1)
SELECT round(100*avg((n>=2)::INT),2) AS night_repeat_pct FROM c;
-- Q9
SELECT period, round(100*sum(refunded)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1;
-- Q10
SELECT count(*)-count(DISTINCT order_id) AS duplicate_rows_removed FROM raw;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group grp, count(*) users FROM read_csv('raw/experiment_assignment.csv') GROUP BY 1),
     o AS (SELECT grp, count(*) n FROM orders WHERE since_launch AND period='Night' GROUP BY 1),
     x AS (SELECT grp, n, users, n*1.0/users AS per_user FROM o JOIN u USING(grp))
SELECT *, round(100*(per_user/(SELECT per_user FROM x WHERE grp='control')-1),2) AS lift_pct FROM x;
