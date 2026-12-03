-- Unity Catalog setup for hackathon-youtube-pipeline
CREATE CATALOG IF NOT EXISTS hackathon;

CREATE SCHEMA IF NOT EXISTS hackathon.youtube
COMMENT 'hackathon schema';

CREATE VOLUME IF NOT EXISTS hackathon.youtube.files;
-- Place video folders here: /Volumes/hackathon/youtube/files/{Video_id}/{Video_id}.mp4
-- MP4 MUST contain an audio stream (verify with ffprobe) - video-only files fail task 01.
