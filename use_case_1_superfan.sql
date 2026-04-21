-- Use Case 1a: 360° Super Fan Ranking
-- Joins GA4 engagement + CRM tier + Big Big Shop spend into a composite score.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
engagement AS (
  SELECT
    user_id,
    COUNTIF(event_name = 'session_start')    AS session_count,
    COUNTIF(event_name = 'video_complete')   AS video_completions,
    COUNTIF(event_name = 'video_start')      AS video_starts,
    SAFE_DIVIDE(
      COUNTIF(event_name = 'video_complete'),
      NULLIF(COUNTIF(event_name = 'video_start'), 0)
    )                                        AS completion_rate
  FROM `YOUR_PROJECT.tvb_demo.ga4_events`
  WHERE user_id IS NOT NULL
  GROUP BY user_id
),

spend AS (
  SELECT
    user_id,
    COUNT(*)         AS transaction_count,
    SUM(amount_hkd)  AS total_spend_hkd
  FROM `YOUR_PROJECT.tvb_demo.crm_transactions`
  GROUP BY user_id
),

members AS (
  SELECT
    user_id,
    tier,
    CASE tier
      WHEN 'Diamond' THEN 3
      WHEN 'Gold'    THEN 2
      WHEN 'Silver'  THEN 1
      ELSE 0
    END AS tier_score
  FROM `YOUR_PROJECT.tvb_demo.crm_members`
  WHERE subscription_status IN ('active', 'expiring_soon')
),

scored AS (
  SELECT
    m.user_id,
    m.tier,
    COALESCE(e.session_count, 0)      AS session_count,
    COALESCE(e.video_completions, 0)  AS video_completions,
    COALESCE(e.completion_rate, 0)    AS completion_rate,
    COALESCE(s.transaction_count, 0)  AS transaction_count,
    COALESCE(s.total_spend_hkd, 0)   AS total_spend_hkd,
    (m.tier_score * 10)
      + (COALESCE(e.session_count, 0) * 0.5)
      + (COALESCE(e.video_completions, 0) * 2)
      + (COALESCE(s.total_spend_hkd, 0) * 0.01) AS composite_score
  FROM members m
  LEFT JOIN engagement e USING (user_id)
  LEFT JOIN spend      s USING (user_id)
)

SELECT
  ROW_NUMBER() OVER (ORDER BY composite_score DESC) AS rank,
  user_id,
  tier,
  session_count,
  video_completions,
  ROUND(completion_rate * 100, 1)  AS completion_rate_pct,
  transaction_count,
  ROUND(total_spend_hkd, 2)        AS total_spend_hkd,
  ROUND(composite_score, 2)        AS composite_score
FROM scored
ORDER BY composite_score DESC
LIMIT 20;
