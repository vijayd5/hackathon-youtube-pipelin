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
# MAGIC ### library install and set environent

# COMMAND ----------

# MAGIC %pip install python-dotenv

# COMMAND ----------

# MAGIC %pip install openai

# COMMAND ----------

# MAGIC %pip install pillow

# COMMAND ----------

# MAGIC %restart_python

# COMMAND ----------

# Set up a widget to receive the Video ID for processing
dbutils.widgets.text("Video_id", "")
Video_id = dbutils.widgets.get("Video_id")
print(f"Video ID received: {Video_id}")

# COMMAND ----------

# DBTITLE 1,Load env vars from home .env
# Load environment variables from .env file in the user's home directory (job runs don't start there)
from dotenv import load_dotenv
import os

load_dotenv("/Workspace/Users/vijaykumar.oracle@gmail.com/.env")

# COMMAND ----------

# DBTITLE 1,Load video metadata header
# MAGIC %md
# MAGIC #### Load video metadata (title, description) from JSON file

# COMMAND ----------

# Load video metadata (title, description) from JSON file
video_metadata_path=f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_metadata.json"
with open(video_metadata_path, "r") as file:
    video_metadata = file.read()
import json
video_metadata = json.loads(video_metadata)
title=video_metadata.get("title")
description=video_metadata.get("description")
print(title)

# COMMAND ----------

# MAGIC %md
# MAGIC ###Create a prompt for thumbnail

# COMMAND ----------

# Create a prompt for thumbnail generation using video title and description
prompt=f"""Create a YouTube thumbnail for a video with provided title and description.
It should look professional, eye-catching, and optimized for click-through.
Use bright colors, bold typography, and a tech/futuristic background
Make it in YouTube thumbnail dimensions.

Below are title and description:
titled= {title} 
description = {description}.
"""

# COMMAND ----------

# Set the output path for the generated thumbnail image
image_output_path=f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_thumbnail.png"

# COMMAND ----------

# MAGIC %md
# MAGIC #### Generate a YouTube thumbnail, save PNG

# COMMAND ----------

# DBTITLE 1,Generate a YouTube thumbnail, save PNG
#FIX_27NOV2026_openai_imagegen_replaced_by_pil_frame_quickfix
# Quick fix: build the thumbnail from a video frame + title overlay with PIL.
# No external API key needed. Original OpenAI code is backed up in
# Hackathon/Upload_Videos_To_Youtube/04_thumbnail_openai_backup.md
# (to be replaced by Gemini AI Studio image generation later).
import subprocess
from PIL import Image, ImageDraw, ImageFont

video_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}.mp4"

# Get video duration via ffprobe
dur_out = subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
     "-of", "default=noprint_wrappers=1:nokey=1", video_path],
    capture_output=True, text=True, check=True)
duration = float(dur_out.stdout.strip())
print(f"Video duration: {duration:.0f}s, using frame at {duration/3:.0f}s")

# Extract one frame at 1/3 of the movie
frame_tmp = "/tmp/thumbnail_frame.png"
subprocess.run(
    ["ffmpeg", "-y", "-ss", str(duration / 3), "-i", video_path,
     "-frames:v", "1", frame_tmp],
    capture_output=True, check=True)

img = Image.open(frame_tmp).convert("RGB").resize((1280, 720))
draw = ImageDraw.Draw(img)

try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 58)
except OSError:
    font = ImageFont.load_default()

# Wrap the title into at most 2 lines that fit the image width
def wrap_title(text, font, max_width):
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines[:2]

lines = wrap_title(title, font, 1180)
y = 720 - 50 - 80 * len(lines)
for ln in lines:
    draw.text((50, y), ln, font=font, fill="yellow", stroke_width=5, stroke_fill="black")
    y += 80

img.save(image_output_path)
print("Thumbnail saved:", image_output_path)

# COMMAND ----------

# Set the output path for the compressed thumbnail image
compressed_image_path=f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_thumbnail_compressed.png"

# COMMAND ----------

# MAGIC %md
# MAGIC ###resize and compress the thumbnail image, before saving

# COMMAND ----------

from PIL import Image
import os

# Define a function to resize and compress the thumbnail image
def resize_and_compress(input_path, output_path,max_size_mb=2):
    img = Image.open(input_path)
    img = img.resize((1280, 720))
    img.save(output_path, optimize=True, quality=85)

# COMMAND ----------

# Call the resize_and_compress function to process the generated thumbnail
resize_and_compress(image_output_path, compressed_image_path)