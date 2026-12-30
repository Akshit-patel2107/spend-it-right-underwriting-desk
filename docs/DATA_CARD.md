# Data Card — Spend It Right

## Summary
- **Location**: `/data/creator_posts.csv` and `/data/sim_creator_pricing.json`
- **Total Records**: 1,191 posts across 60 anonymized creators (`C-001`..`C-060`)
- **Real Subset (`is_real = True`)**: 1,023 posts across 48 Indian creators (`C-001`..`C-048`), extracted from the public Indian YouTube Trending dataset (`INvideos.csv`, retrieved 2026-12-30).
- **Simulated Subset (`is_real = False`, `SIM`)**: 168 posts across 12 synthetic campaign-domain and edge-case creators (`C-049`..`C-060`), plus all INR pricing rate cards, turnaround days, and brand safety constraints in `/data/sim_creator_pricing.json`.

## Schema (`/data/creator_posts.csv`)
`creator_id, post_id, posted_at, content_type, topic_tags, caption, views, likes, comments, shares, engagement_rate, follower_count_at_collection, follower_count_later, is_real, source_url, collected_at`

## Anonymization & Labeling Guarantees
1. Creator names (`channel_title`) were hashed/mapped to `C-001`..`C-060` during ingestion and permanently discarded.
2. Every number originating from simulated fields carries `label="SIM"` in `NumberGateway` and renders with an explicit `SIM` badge in the UI.
3. Missing real fields (`shares`, subscriber counts in `INvideos.csv`) are documented honestly rather than misrepresented as real measurements.
