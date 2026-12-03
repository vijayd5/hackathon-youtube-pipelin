CREATE TABLE IF NOT EXISTS hackathon.youtube.videos_uploaded (
  uid STRING,
  youtube_video_id STRING,
  title STRING,
  description STRING,
  tags ARRAY<STRING>,
  chunk_id BIGINT,
  start_time STRING,
  end_time STRING,
  char_length BIGINT,
  chunk_text STRING
);

COMMENT ON TABLE hackathon.youtube.videos_uploaded IS 'Transcript chunks per uploaded YouTube video (written by notebook 05 after upload).';
