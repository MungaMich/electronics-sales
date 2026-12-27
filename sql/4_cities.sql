-- Do cities differ in how many orders they place, or in how much each order is worth?
WITH order_totals AS (
    SELECT order_id, SUM(quantity * unit_price) AS value
    FROM order_lines
    GROUP BY order_id
)
SELECT
    o.city,
    COUNT(*)                                      AS orders,
    SUM(t.value)                                  AS revenue,
    AVG(t.value)                                  AS average_order
FROM orders AS o
JOIN order_totals AS t USING (order_id)
GROUP BY o.city
ORDER BY revenue DESC;
