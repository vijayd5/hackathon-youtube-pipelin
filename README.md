# hackathon-youtube-pipeline

End-to-end Databricks pipeline: video → audio → Whisper transcript → AI title/description → thumbnail → YouTube upload, with DBU budget gating, one-by-one dispatch, monitoring, and resume automation.

## Structure

- `sql/` — catalog/schema/volume setup, table DDL, seed data
- `notebooks/` — 12 notebooks: pipeline 00-05 + support (budget/monitor/resume) + `06_Youtube_API_Ingest` (metadata + comments via YouTube API) + `07_Sentiment_Analysis` (comment sentiment → `videos_comments_sentiments`)
- `jobs/` — Databricks job definitions (JSON)
- `docs/` — run metrics and notes

## Unity Catalog objects

- Catalog `hackathon`, schema `hackathon.youtube`, volume `hackathon.youtube.files`
- Tables: `videos_uploaded`, `videos_data`, `videos_comments`, `videos_comments_sentiments`

## Pipeline job (ID 359307775106102)

`video_to_audio` → `audio_to_transcript` → (`check_budget`, `monitor_task2` in parallel) → `generate_title_desc` → `generate_thumbnail` → `upload_to_youtube`

## Prerequisites

- Video folders at `/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}.mp4` (must contain an audio stream)
- `.env` in workspace home with `gmail_app_password`; optional `OPENAI_API_KEY` / `GEMINI_API_KEY`

## Run

1. Run `sql/setup/00_catalog_schema_volume.sql` and table DDLs
2. Import notebooks, create jobs from `jobs/*.json`
3. Drop a video folder into the volume, then trigger the dispatcher job (`dry_run=false`) or the pipeline job with `Video_id`/`email_id` params
