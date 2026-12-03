CREATE TABLE IF NOT EXISTS hackathon.youtube.videos_data (
  video_id STRING,
  title STRING,
  description STRING,
  tags ARRAY<STRING>,
  publishedAt STRING,
  viewCount BIGINT,
  likeCount BIGINT,
  favoriteCount BIGINT,
  commentCount BIGINT,
  duration STRING
);

COMMENT ON TABLE hackathon.youtube.videos_data IS 'YouTube video statistics for channel videos.';
