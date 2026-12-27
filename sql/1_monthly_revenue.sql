-- Is monthly revenue driven by the number of orders or by the value of each order?
WITH order_totals AS (
    SELECT order_id, SUM(quantity * unit_price) AS value
    FROM order_lines
    GROUP BY order_id
)
SELECT
    CAST(strftime('%m', o.ordered_at) AS INTEGER) AS month,
    COUNT(*)                                      AS orders,
    SUM(t.value)                                  AS revenue,
    SUM(t.value) / COUNT(*)                       AS average_order
FROM orders AS o
JOIN order_totals AS t USING (order_id)
GROUP BY month
ORDER BY month;
