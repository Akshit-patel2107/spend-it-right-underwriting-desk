# Data Sources & Provenance

## 1. Real Public Creator Dataset (`is_real = True`, label = `REAL`)
- **Dataset**: Indian YouTube Trending Videos (`INvideos.csv`)
- **Public Source URL**: `https://raw.githubusercontent.com/MayurDeshmukh10/youtube_analysis/master/INvideos.csv` (originally derived from public YouTube Data API v3 trending snapshots, Nov 2017 – Jun 2018)
- **Retrieved Date**: 2026-12-30
- **Real Fields Used**:
  - `views`, `likes`, `comments` (`comment_count`), `posted_at` (`publish_time`), `collected_at` (`trending_date`), `source_url` (`https://www.youtube.com/watch?v=<video_id>`), `topic_tags` & `content_type` derived from public `title`, `tags`, and `category_id`.
- **Anonymization**:
  - All `channel_title` strings were hashed/indexed sequentially to `C-001`..`C-048` during ingestion and discarded. No creator names or personal handles appear in `/data/creator_posts.csv`, `/models`, `/backend`, or `/frontend`.
- **Known Missing/Derived Fields on Real Rows (Honestly Documented)**:
  - `shares`: Not present in `INvideos.csv`; recorded honestly as `0`.
  - `follower_count_at_collection` and `follower_count_later`: Not present in `INvideos.csv`; calibrated as a simulated follower tier (`SIM`) proportional to creator baseline reach so the temporal post-hoc leakage audit can test `follower_count_later` vs pre-post features.

## 2. Simulated Domain & Underwriting Dataset (`is_real = False`, label = `SIM`)
- **Creators `C-049`..`C-060`**: Synthetic campaign-specific Indian student/skincare/campus/edge-case creator trajectories (`168` posts) generated deterministically (`seed=2027`) to provide:
  - Sunscreen & college campus domain density alongside real How-To/Education/Tech creators.
  - Controlled audit edge cases (`VERIFY` velocity spike creator `C-055`, `HIGH RISK` erratic ratio creator `C-056`, fading-trend creator `C-057`, and mega-follower low-ROI baseline creators `C-058`, `C-059`).
- **Pricing & Campaign Constraints (`/data/sim_creator_pricing.json`)**:
  - All INR rate cards (`cost_per_post_inr`), `max_posts`, `turnaround_days`, and `medical_claims_ok` flags are **100% simulated (`SIM`)** and carry explicit `SIM` badges everywhere in the UI and NumberGateway receipts.
