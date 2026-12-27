-- Which categories bring in the money, and which bring in the orders?
SELECT
    p.category,
    SUM(l.quantity)                                                                  AS units,
    SUM(l.quantity * l.unit_price)                                                   AS revenue,
    1.0 * SUM(l.quantity * l.unit_price) / SUM(SUM(l.quantity * l.unit_price)) OVER () AS revenue_share,
    1.0 * COUNT(DISTINCT l.order_id) / (SELECT COUNT(*) FROM orders)                 AS share_of_orders
FROM order_lines AS l
JOIN products AS p USING (product)
GROUP BY p.category
ORDER BY revenue DESC;
