DROP TABLE IF EXISTS gold.air_quality_monthly;

CREATE TABLE gold.air_quality_monthly AS
SELECT
    city_name,
    date_trunc('month', local_date)::date       AS month,
    CASE
        WHEN extract(month FROM date_trunc('month', local_date)) IN (12, 1, 2) THEN 'Winter'
        WHEN extract(month FROM date_trunc('month', local_date)) IN (3, 4, 5)  THEN 'Spring'
        WHEN extract(month FROM date_trunc('month', local_date)) IN (6, 7, 8)  THEN 'Summer'
        ELSE 'Autumn'
    END                                         AS season,
    count(*)                                    AS days_count,
    round(avg(pm10_mean), 2)                    AS pm10_mean,
    round(avg(pm2_5_mean), 2)                   AS pm2_5_mean,
    round(max(pm2_5_max), 2)                    AS pm2_5_max,
    round(avg(no2_mean), 2)                     AS no2_mean,
    round(avg(so2_mean), 2)                     AS so2_mean,
    round(avg(ozone_mean), 2)                   AS ozone_mean,
    round(avg(co_mean), 2)                      AS co_mean,
    round(avg(aqi_mean), 1)                     AS aqi_mean,
    count(*) FILTER (WHERE aqi_category IN ('Poor', 'Very poor', 'Extremely poor'))
                                                AS bad_aqi_days
FROM gold.air_quality_daily
GROUP BY city_name, date_trunc('month', local_date);

ALTER TABLE gold.air_quality_monthly ADD PRIMARY KEY (city_name, month);