-- Daily air quality per city, using the Polish local day 
--  Thresholds for the European index, from EEA documentation

DROP TABLE IF EXISTS gold.air_quality_daily;

CREATE TABLE gold.air_quality_daily AS
SELECT
    city_name,
    (date AT TIME ZONE 'Europe/Warsaw')::date   AS local_date,
    count(*)                                    AS hours_count,
    round(avg(pm10)::numeric, 2)                AS pm10_mean,
    round(avg(pm2_5)::numeric, 2)               AS pm2_5_mean,
    round(max(pm2_5)::numeric, 2)               AS pm2_5_max,
    round(avg(nitrogen_dioxide)::numeric, 2)    AS no2_mean,
    round(avg(sulphur_dioxide)::numeric, 2)     AS so2_mean,
    round(avg(ozone)::numeric, 2)               AS ozone_mean,
    round(avg(carbon_monoxide)::numeric, 2)     AS co_mean,
    round(avg(european_aqi)::numeric, 1)        AS aqi_mean,
    round(max(european_aqi)::numeric, 1)        AS aqi_max,
    CASE
        WHEN avg(european_aqi) <= 20 THEN 'Good'
        WHEN avg(european_aqi) <= 40 THEN 'Fair'
        WHEN avg(european_aqi) <= 60 THEN 'Moderate'
        WHEN avg(european_aqi) <= 80 THEN 'Poor'
        WHEN avg(european_aqi) <= 100 THEN 'Very poor'
        ELSE 'Extremely poor'
    END                                         AS aqi_category
FROM public.air_quality
GROUP BY city_name, (date AT TIME ZONE 'Europe/Warsaw')::date;

ALTER TABLE gold.air_quality_daily ADD PRIMARY KEY (city_name, local_date);