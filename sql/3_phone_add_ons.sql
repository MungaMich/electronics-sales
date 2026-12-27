-- When someone buys a phone, how often do they add a matching cable or headphones?
WITH phones AS (
    SELECT DISTINCT order_id, product AS phone
    FROM order_lines
    WHERE product IN ('iPhone', 'Google Phone', 'Vareebadd Phone')
),
add_ons AS (
    SELECT
        order_id,
        MAX(product = 'Lightning Charging Cable')   AS lightning,
        MAX(product = 'USB-C Charging Cable')       AS usb_c,
        MAX(product LIKE '%Headphones')             AS headphones
    FROM order_lines
    GROUP BY order_id
)
SELECT
    phone,
    COUNT(*)                                                                 AS phone_orders,
    SUM(CASE WHEN phone = 'iPhone' THEN lightning ELSE usb_c END)            AS with_cable,
    SUM(headphones)                                                          AS with_headphones,
    SUM(MAX(headphones, CASE WHEN phone = 'iPhone' THEN lightning ELSE usb_c END)) AS with_either
FROM phones
JOIN add_ons USING (order_id)
GROUP BY phone
ORDER BY phone_orders DESC;
