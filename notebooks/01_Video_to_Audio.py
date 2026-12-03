# Databricks notebook source
# DBTITLE 1,Skip if already uploaded
#CHANGE_27NOV2026_skip_if_already_uploaded
# CHANGE REQUEST 3: if this video was already uploaded to YouTube, skip this task entirely.
# uploaded.flag is written by task 05 after a successful upload.
import os
dbutils.widgets.text("Video_id", "")
_video_id = dbutils.widgets.get("Video_id").strip()
_flag_path = f"/Volumes/hackathon/youtube/files/{_video_id}/uploaded.flag"
if _video_id and os.path.exists(_flag_path):
    with open(_flag_path) as _f:
        print(f"{_video_id} already uploaded to YouTube ({_f.read().strip()}) — skipping this task.")
    dbutils.notebook.exit("skipped_already_uploaded")
print(f"No uploaded.flag for '{_video_id}' — proceeding with this task.")

# COMMAND ----------

# MAGIC %md
# MAGIC ##import moviepy , Video_id Widget

# COMMAND ----------

# Install the moviepy library for video and audio processing
%pip install moviepy
import moviepy
print(moviepy.__version__)
%restart_python

# COMMAND ----------

# Create a text widget to input the video ID and retrieve its value
# This allows dynamic selection of the video to process

dbutils.widgets.text("Video_id", "")  # Create a text widget for video ID input
Video_id = dbutils.widgets.get("Video_id")  # Retrieve the value entered in the widget
#Video_id = "7682547-hd_1920_1080_24fps"
print(f"Video ID received: {Video_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC #Filepath for mp4 & wav

# COMMAND ----------

# Construct file paths for the input MP4 video and output WAV audio
mp4_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}.mp4"
wav_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}.wav"

# COMMAND ----------

# MAGIC %md
# MAGIC #getting wav out of mp4

# COMMAND ----------

# Extract audio from the video file and save it as a WAV file
from moviepy import VideoFileClip

with VideoFileClip(mp4_path) as video:
    if video.audio is None:
        raise ValueError(f"No audio stream found in {mp4_path}")
    video.audio.write_audiofile(wav_path, fps=16000)