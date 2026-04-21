# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a demo project for TVB (a Hong Kong media company) showcasing how GA4 (Google Analytics 4) behavioral data can be integrated with TVB's internal business systems via **Google Cloud BigQuery** to unlock deeper business insights.

The core pitch: GA4 data in isolation is just "click counts." The value comes from joining it with internal systems (CRM, CMS, broadcast logs, ad server) inside BigQuery.

## Four Demo Use Cases

### 1. 360° User Profile
- Join GA4 `User ID` with internal **CRM** member database
- Identify "super fans" active across TV, streaming, and e-commerce
- Build churn prediction: users with expiring subscriptions + declining GA4 engagement → trigger retention campaigns

### 2. Content Intelligence (Content ROI)
- Join GA4 page/video metrics with **CMS** metadata (drama type, cast, production cost, schedule)
- Measure actor drawing power via GA4 bounce rates on clips
- Track "content-to-commerce" lift: traffic spikes on e-commerce pages correlated with drama airtime

### 3. O2O Attribution (On-air to Online)
- Cross-reference internal **broadcast logs** (timestamps) with GA4 real-time data at minute-level granularity
- Measure traffic spikes on landing pages immediately after TV ad airings (e.g., Jade channel)
- Optimize TV+mobile interaction patterns (QR code scans, search correlation)

### 4. Ad Inventory Optimization
- Export GA4 audience segments into the internal **Ad Server**
- Real-time audience labeling (e.g., user watching parenting dramas → tag as high-intent baby product buyer → higher CPM)
- Forecast ad inventory using historical GA4 traffic trends + upcoming program schedule

## Technical Architecture

**BigQuery as the central hub:**
1. GA4 raw data → free export to BigQuery
2. Internal systems (SQL Server / Oracle / ERP) → sync to BigQuery
3. All joins, deep analysis, and ML models (purchase prediction, churn scoring) run in BigQuery

## Business Framing

When building demos or presentations, lead with **revenue** and **retention** metrics — not pageviews. The audience (executives) cares about how traffic converts to money. The analogy used: traditional ratings are a "rear-view mirror"; GA4 + internal data is "LiDAR" (real-time, predictive).
