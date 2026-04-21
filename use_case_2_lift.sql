-- Use Case 2a: Per-Ad Traffic Lift
-- For each ad break, counts GA4 page_views on the matching landing_page_slug
-- in the 5-minute window before vs after the ad aired.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
ad_breaks AS (
  SELECT
    log_id,
    channel,
    program_name,
    ad_name,
    landing_page_slug,
    CAST(air_start_timestamp AS TIMESTAMP)                                      AS air_ts,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL -5 MINUTE)  AS window_before_start,
    TIMESTAMP_ADD(CAST(air_start_timestamp AS TIMESTAMP), INTERVAL  5 MINUTE)  AS window_after_end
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

lift AS (
  SELECT
    a.log_id,
    a.channel,
    a.program_name,
    a.ad_name,
    a.landing_page_slug,
    a.air_ts,
    COUNTIF(p.event_ts BETWEEN a.window_before_start AND a.air_ts)   AS views_before,
    COUNTIF(p.event_ts BETWEEN a.air_ts AND a.window_after_end)      AS views_after
  FROM ad_breaks a
  LEFT JOIN page_views p
    ON p.page_location LIKE CONCAT('%', a.landing_page_slug, '%')
  GROUP BY 1, 2, 3, 4, 5, 6
)

SELECT
  log_id,
  channel,
  program_name,
  ad_name,
  landing_page_slug,
  FORMAT_TIMESTAMP('%Y-%m-%d %H:%M', air_ts, 'Asia/Hong_Kong') AS air_time_hkt,
  views_before,
  views_after,
  views_after - views_before                                    AS absolute_lift,
  ROUND(
    SAFE_DIVIDE(views_after - views_before, NULLIF(views_before, 0)) * 100,
    1
  )                                                             AS lift_pct
FROM lift
ORDER BY lift_pct DESC
LIMIT 50;
