CREATE TABLE IF NOT EXISTS hackathon.youtube.videos_comments_sentiments (
  comment_id STRING,
  sentiment STRING
);

COMMENT ON TABLE hackathon.youtube.videos_comments_sentiments IS 'AI-classified sentiment per comment (positive/neutral/negative).';
