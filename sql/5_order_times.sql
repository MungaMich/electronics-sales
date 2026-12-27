-- When do people order? Counts per hour, for an average weekday and weekend day.
WITH stamped AS (
    SELECT
        CAST(strftime('%H', ordered_at) AS INTEGER)       AS hour,
        strftime('%w', ordered_at) IN ('0', '6')          AS weekend,
        date(ordered_at)                                  AS day
    FROM orders
),
days AS (
    SELECT weekend, COUNT(DISTINCT day) AS number_of_days FROM stamped GROUP BY weekend
)
SELECT s.hour, s.weekend, 1.0 * COUNT(*) / d.number_of_days AS orders_per_day
FROM stamped AS s
JOIN days AS d USING (weekend)
GROUP BY s.hour, s.weekend
ORDER BY s.weekend, s.hour;
