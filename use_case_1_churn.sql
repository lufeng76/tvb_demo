-- Use Case 1b: Churn Risk Cohort
-- Members whose subscription expires within 30 days AND whose GA4 session count
-- dropped >50% in the last 14 days vs the prior 14 days.
-- Replace YOUR_PROJECT with your GCP project ID.

WITH
session_counts AS (
  SELECT
    user_id,
    COUNTIF(
      event_name = 'session_start'
      AND PARSE_DATE('%Y%m%d', event_date)
            >= DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
    ) AS sessions_last_14d,
    COUNTIF(
      event_name = 'session_start'
      AND PARSE_DATE('%Y%m%d', event_date)
            >= DATE_SUB(CURRENT_DATE(), INTERVAL 28 DAY)
      AND PARSE_DATE('%Y%m%d', event_date)
            <  DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
    ) AS sessions_prior_14d
  FROM `YOUR_PROJECT.tvb_demo.ga4_events`
  WHERE user_id IS NOT NULL
  GROUP BY user_id
),

expiring_members AS (
  SELECT
    m.user_id,
    m.tier,
    m.subscription_expiry,
    DATE_DIFF(m.subscription_expiry, CURRENT_DATE(), DAY)  AS days_to_expiry,
    COALESCE(s.sessions_last_14d, 0)                       AS sessions_last_14d,
    COALESCE(s.sessions_prior_14d, 0)                      AS sessions_prior_14d,
    SAFE_DIVIDE(
      COALESCE(s.sessions_last_14d, 0),
      NULLIF(COALESCE(s.sessions_prior_14d, 0), 0)
    )                                                       AS session_retention_ratio
  FROM `YOUR_PROJECT.tvb_demo.crm_members` m
  LEFT JOIN session_counts s USING (user_id)
  WHERE
    m.subscription_status IN ('active', 'expiring_soon')
    AND DATE_DIFF(m.subscription_expiry, CURRENT_DATE(), DAY) BETWEEN 0 AND 30
)

SELECT
  user_id,
  tier,
  subscription_expiry,
  days_to_expiry,
  sessions_last_14d,
  sessions_prior_14d,
  ROUND(COALESCE(session_retention_ratio, 0) * 100, 1) AS session_retention_pct,
  CASE
    WHEN session_retention_ratio < 0.5 OR sessions_prior_14d = 0 THEN 'HIGH'
    WHEN session_retention_ratio < 0.75                           THEN 'MEDIUM'
    ELSE                                                               'LOW'
  END AS churn_risk_level
FROM expiring_members
WHERE session_retention_ratio < 0.5 OR sessions_prior_14d = 0
ORDER BY days_to_expiry ASC, sessions_last_14d ASC;
