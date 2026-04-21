-- Use Case 2b: Best-Performing Ad Slots
-- Ranks program/time-slot combinations by average post-airing traffic lift
-- across 30 days. Use to set premium CPM pricing for high-lift slots.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
ad_breaks AS (
  SELECT
    log_id,
    channel,
    program_name,
    landing_page_slug,
    CAST(air_start_timestamp AS TIMESTAMP)                                     AS air_ts,
    EXTRACT(HOUR FROM CAST(air_start_timestamp AS TIMESTAMP)
            AT TIME ZONE 'Asia/Hong_Kong')                                     AS air_hour_hkt,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL -5 MINUTE) AS before_start,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL  5 MINUTE) AS after_end
  FROM `YOUR_PROJECT.tvb_demo.broadcast_logs`
  WHERE segment_type = 'ad_break'
),

page_views AS (
  SELECT
    TIMESTAMP_MICROS(event_timestamp) AS event_ts,
    (
      SELECT ep.value.string_value
      FROM UNNEST(event_params) AS ep
      WHERE ep.key = 'page_location'
      LIMIT 1
    ) AS page_location
  FROM `YOUR_PROJECT.tvb_demo.ga4_events`
  WHERE event_name = 'page_view'
),

lift_per_ad AS (
  SELECT
    a.log_id,
    a.channel,
    a.program_name,
    a.air_hour_hkt,
    COUNTIF(p.event_ts BETWEEN a.before_start AND a.air_ts)   AS views_before,
    COUNTIF(p.event_ts BETWEEN a.air_ts AND a.after_end)      AS views_after
  FROM ad_breaks a
  LEFT JOIN page_views p
    ON p.page_location LIKE CONCAT('%', a.landing_page_slug, '%')
  GROUP BY 1, 2, 3, 4
),

slot_performance AS (
  SELECT
    program_name,
    channel,
    air_hour_hkt,
    COUNT(*)                                                                    AS ad_breaks_sampled,
    ROUND(AVG(SAFE_DIVIDE(views_after - views_before,
                          NULLIF(views_before, 0)) * 100), 1)                  AS avg_lift_pct,
    ROUND(AVG(views_after), 1)                                                  AS avg_post_air_views
  FROM lift_per_ad
  GROUP BY 1, 2, 3
  HAVING COUNT(*) >= 2
)

SELECT
  ROW_NUMBER() OVER (ORDER BY avg_lift_pct DESC) AS rank,
  program_name,
  channel,
  CONCAT(CAST(air_hour_hkt AS STRING), ':00')    AS time_slot_hkt,
  ad_breaks_sampled,
  avg_lift_pct,
  avg_post_air_views
FROM slot_performance
ORDER BY avg_lift_pct DESC
LIMIT 15;
