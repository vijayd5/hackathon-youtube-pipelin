CREATE TABLE IF NOT EXISTS hackathon.youtube.videos_comments (
  video_id STRING,
  comment_id STRING,
  author STRING,
  text STRING,
  likes BIGINT,
  published_at STRING,
  reply_count BIGINT
);

COMMENT ON TABLE hackathon.youtube.videos_comments IS 'YouTube comments per video.';
