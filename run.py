import duckdb, os
c = duckdb.connect()
c.execute(open('analysis.sql').read())
for block in open('queries.sql').read().split('-- ')[1:]:
    name, q = block.split('\n', 1)
    print(name); print(c.sql(q).df().to_string(index=False))
c.execute("COPY (SELECT ts::DATE AS day, hour(ts) AS hour, city, store_id, period, grp, customer_id, gmv, discount, delivery_fee, refunded, net_revenue, rider_cost, (delivered<=promised) AS on_time FROM orders WHERE since_launch) TO 'data/orders.parquet' (COMPRESSION zstd)")
c.execute("COPY store_nights TO 'data/store_nights.parquet'")
