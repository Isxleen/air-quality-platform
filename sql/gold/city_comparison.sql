-- One row per city: overall means and share of bad-air days
--  pm2_5_rank = 1 more polluted city
DROP TABLE IF EXISTS gold.city_comparison;

CREATE TABLE gold.city_comparison AS
SELECT
    city_name,
    count(*)                                    AS days_count,
    round(avg(pm2_5_mean), 2)                   AS pm2_5_mean,
    round(avg(pm10_mean), 2)                    AS pm10_mean,
    round(avg(no2_mean), 2)                     AS no2_mean,
    round(avg(aqi_mean), 1)                     AS aqi_mean,
    round(100.0 * count(*) FILTER (WHERE aqi_category IN ('Poor', 'Very poor', 'Extremely poor'))
          / count(*), 1)                        AS bad_aqi_days_pct,
    rank() OVER (ORDER BY avg(pm2_5_mean) DESC) AS pm2_5_rank
FROM gold.air_quality_daily
GROUP BY city_name;

ALTER TABLE gold.city_comparison ADD PRIMARY KEY (city_name);