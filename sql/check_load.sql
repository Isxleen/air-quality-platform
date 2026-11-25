SELECT city_name,
       count(*)                                AS row_count,
       min(date) AT TIME ZONE 'Europe/Warsaw'  AS first_local_time,
       max(date) AT TIME ZONE 'Europe/Warsaw'  AS last_local_time,
       count(*) FILTER (WHERE pm2_5 IS NULL)   AS pm2_5_nulls,
       round(avg(pm2_5)::numeric, 1)           AS pm2_5_mean
FROM public.air_quality
GROUP BY city_name
ORDER BY pm2_5_mean DESC;