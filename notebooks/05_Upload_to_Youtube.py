# Databricks notebook source
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC # Notebook Functionality Overview
# MAGIC
# MAGIC This notebook is designed to facilitate the process of uploading videos to YouTube, managing their metadata, and notifying users via email. 
# MAGIC
# MAGIC 1. **Widget setup for user input (video and email IDs)**: The notebook begins by creating interactive widgets that allow users to input their video file path and email address for notifications.
# MAGIC 2. **File path definitions for video assets**: It defines the necessary file paths for accessing video assets and related resources required for processing.
# MAGIC 3. **Installation of required libraries (Google API, dotenv, vector search)**: The notebook installs essential libraries, including the Google API client for YouTube, dotenv for environment variable management, and vector search for enhanced data retrieval.
# MAGIC 4. **Authentication and YouTube API client setup**: It handles authentication with the YouTube API, setting up the client to enable video uploads and metadata management.
# MAGIC 5. **Reading and parsing video metadata**: The notebook reads the video file and extracts relevant metadata, such as title, description, and tags, which are necessary for the upload.
# MAGIC 6. **Uploading video and setting thumbnail on YouTube**: It uploads the video to YouTube and sets a custom thumbnail, ensuring that the video is presented attractively on the platform.
# MAGIC 7. **Reading and chunking transcript text**: The transcript of the video is read and chunked into manageable pieces for further processing and analysis.
# MAGIC 8. **Creating Spark DataFrames for video and transcript**: Spark DataFrames are created to efficiently handle and manipulate the video and transcript data for analysis.
# MAGIC 9. **Joining DataFrames and writing to Delta table**: The DataFrames are joined to consolidate the video and transcript information, which is then written to a Delta table for persistent storage.
# MAGIC 10. **Sending email notification to user**: After the upload process is complete, an email notification is sent to the user, confirming the successful upload and providing relevant details.
# MAGIC 11. **Initializing and syncing Databricks vector search index**: Finally, the notebook initializes and syncs a vector search index in Databricks, enabling efficient searching and retrieval of video content based on the transcript data.

# COMMAND ----------

# DBTITLE 1,Skip if already uploaded
#CHANGE_27NOV2026_skip_if_already_uploaded
# CHANGE REQUEST 3: if this video was already uploaded to YouTube, skip this task entirely.
# uploaded.flag is written by this notebook's final cell after a successful upload.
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

# DBTITLE 1,Note: flag-write cell moved to cell 10
# MAGIC %md
# MAGIC # NOTE (28 Nov 2026)
# MAGIC
# MAGIC The cell that was originally cell 2 here — **"Write uploaded.flag after successful upload"** — has been **moved to cell 10**, right after "Store YouTube video ID". It previously ran before `Video_id` (widget cell) and `youtube_video_id` (upload cell) were defined, causing `NameError` in runs 967768048291421 / 645354939080402 / 136933532851411.
# MAGIC
# MAGIC The flag is now written only **after the upload succeeds**, so future runs can safely skip already-uploaded videos.

# COMMAND ----------

# DBTITLE 1,Install libs (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell installs the required Google API client libraries for interacting with YouTube.

# COMMAND ----------

# DBTITLE 1,Install Google API and dotenv libraries
#FIX_27NOV2026_cells_copied_from_home_05_upload_notebook
#FIX_27NOV2026_dotenv_package_fix
%pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client python-dotenv

# COMMAND ----------

# DBTITLE 1,Restart python after installs
# MAGIC %restart_python

# COMMAND ----------

# DBTITLE 1,Widget setup (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## This cell sets up widgets to receive video and email IDs from the user.
# MAGIC It captures the input from the user and prints the received video ID.

# COMMAND ----------

# DBTITLE 1,Widget setup
# Widget setup for video and email IDs
dbutils.widgets.text("Video_id", "")
Video_id = dbutils.widgets.get("Video_id")

dbutils.widgets.text("email_id", "")
email_id = dbutils.widgets.get("email_id")

print(f"Video ID received: {Video_id}")

# COMMAND ----------

# DBTITLE 1,File paths (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell defines file paths for the video metadata, video file, and thumbnail image based on the provided video ID.

# COMMAND ----------

# DBTITLE 1,Define file paths for video assets
# Define file paths for video assets
video_metadata_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_metadata.json"
video_file =          f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}.mp4"
thumbnail_path =      f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_thumbnail_compressed.png"

# COMMAND ----------

# DBTITLE 1,YouTube auth (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell authenticates and builds the YouTube API client using OAuth2 credentials.

# COMMAND ----------

# DBTITLE 1,Authenticate YouTube API client
# Authenticate and build YouTube API client using OAuth2 credentials
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
creds = Credentials.from_authorized_user_file("/Volumes/hackathon/input_data/input_volume/token/token_channel_2_force_ssl_3.json", SCOPES)
youtube = build("youtube", "v3", credentials=creds)

# COMMAND ----------

# DBTITLE 1,Read metadata (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell reads and parses the video metadata from a JSON file, extracting the title, description, and tags.

# COMMAND ----------

# DBTITLE 1,Read and parse video metadata
# Read and parse video metadata from JSON file
with open(video_metadata_path, "r") as file:
    video_metadata = file.read()
import json
video_metadata = json.loads(video_metadata)
title=video_metadata.get("title")
description=video_metadata.get("description")
tags=video_metadata.get("tags").split(",")
print(title)
print(description)
print(tags)

# COMMAND ----------

# DBTITLE 1,Upload video (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell uploads the video to YouTube using the YouTube Data API and prints the upload progress.

# COMMAND ----------

# DBTITLE 1,Upload video to YouTube
# Upload video to YouTube using API and print upload progress
from googleapiclient.http import MediaFileUpload
body = {
    "snippet": {
        "title": title,
        "description": description,
        "tags": tags,
        "categoryId": "28"
    },
    "status": {
        "privacyStatus": "public"
    }
}

# Prepare media file with resumable upload support
media = MediaFileUpload(video_file, chunksize=-1, resumable=True)

# Create and execute request to upload video
request = youtube.videos().insert(
    part="snippet,status",
    body=body,
    media_body=media
)

response = None
while response is None:
    status, response = request.next_chunk()
    if status:
        print(f"Upload progress: {int(status.progress() * 100)}%")
print(f"Video uploaded. Video ID: {response['id']}")

# COMMAND ----------

# DBTITLE 1,Extract video ID (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## Extract the YouTube Video Id

# COMMAND ----------

# DBTITLE 1,Store YouTube video ID
# Store and print the YouTube video ID after upload
youtube_video_id=response['id']
print(f"Video ID ={youtube_video_id}")

# COMMAND ----------

# DBTITLE 1,Write uploaded.flag after successful upload
#CHANGE_27NOV2026_write_uploaded_flag
# CHANGE REQUEST 3: record successful upload so future pipeline runs skip this Video_id from task 1 onward
# Runs after the upload succeeds; uses Video_id (re-defined in the widget cell after %restart_python) and youtube_video_id from the upload cell
from datetime import datetime, timezone
_flag_path = f"/Volumes/hackathon/youtube/files/{Video_id}/uploaded.flag"
with open(_flag_path, "w") as _f:
    _f.write(f"youtube_video_id={youtube_video_id} uploaded_at={datetime.now(timezone.utc).isoformat()}")
print(f"Wrote {_flag_path}")

# COMMAND ----------

# DBTITLE 1,Thumbnail (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell sets the YouTube video thumbnail using the YouTube Data API.

# COMMAND ----------

# DBTITLE 1,Set YouTube video thumbnail
# Set YouTube video thumbnail using API
youtube.thumbnails().set(
        videoId=youtube_video_id,
        media_body=MediaFileUpload(thumbnail_path)
    ).execute()
print("Thumbnail set")

# COMMAND ----------

# DBTITLE 1,Load dotenv (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell loads environment variables from a .env file using the dotenv package.

# COMMAND ----------

# DBTITLE 1,Load env vars from home .env
#FIX_27NOV2026_load_dotenv_explicit_home_path (plain load_dotenv() fails in job runs - cwd is not home)
from dotenv import load_dotenv
import os
load_dotenv("/Workspace/Users/vijaykumar.oracle@gmail.com/.env")

# COMMAND ----------

# DBTITLE 1,Gmail password (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell retrieves the Gmail app password from environment variables for email sending.

# COMMAND ----------

# DBTITLE 1,Get Gmail app password from env
import os
# Get Gmail app password from environment variables
gmail_app_password= os.getenv("gmail_app_password")
print("gmail password loaded:", gmail_app_password is not None)

# COMMAND ----------

# DBTITLE 1,Send email (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell sends an email notification to the user with the YouTube video link after the upload process is completed.

# COMMAND ----------

# DBTITLE 1,Send email with YouTube video link
#FIX_27NOV2026_cells_copied_from_home_05_upload_notebook
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Gmail account credentials
EMAIL = "vijaykumar.oracle@gmail.com"
APP_PASSWORD = gmail_app_password

# Email details
to_email = email_id
subject = "Video Uploaded to Youtube DatabricksFreeAccountHackathon Channel"
body = f"""Dear Sender,

Thank you for uploading a video to the DatabricksFreeAccountHackathon YouTube channel. 
Your video has been uploaded successfully at the following URL:

https://www.youtube.com/watch?v={youtube_video_id}

Please reach out to vijaykumar.oracle@gmail.com in case any support is required.

Thanks
Narender Kumar
"""

# Send email notification to user with YouTube video link
msg = MIMEMultipart()
msg["From"] = EMAIL
msg["To"] = to_email
msg["Subject"] = subject
msg.attach(MIMEText(body, "plain"))

try:
    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(EMAIL, APP_PASSWORD)
        server.send_message(msg)
    print("Email sent successfully!")
except Exception as e:
    print("Error:", e)

# COMMAND ----------

# DBTITLE 1,Append to Delta (note)
# MAGIC %md
# MAGIC #CHANGE_28NOV2026_restore_md_cells_from_home_nb
# MAGIC ## The next cell reads the transcript, parses and chunks it into structured rows, joins the video metadata, and appends the final DataFrame to the `hackathon.youtube.videos_uploaded` Delta table.

# COMMAND ----------

# DBTITLE 1,Append video + transcript chunks to videos_uploaded
# Append video + transcript chunks to hackathon.youtube.videos_uploaded
# Restores the Delta write dropped in the Nov 27 reorg (the orphaned
# 05_upload_to_Youtube copy was this table's only writer before this cell).
# IDEMPOTENCY: the first cell's uploaded.flag guard already prevents duplicate
# uploads for already-uploaded videos, so this cell only runs on genuinely
# fresh uploads. Non-fatal by design: never raise — the video is already live.
import io
import csv
import pandas as pd
from pyspark.sql import Row
from pyspark.sql.functions import expr

try:
    # Read the transcript (small file, driver-side)
    transcript_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_transcript.txt"
    with open(transcript_path, "r") as file:
        transcript_text = file.read()

    # --- parse/chunk logic reused from the orphan notebook's proven cells ---
    def parse_transcript(csv_text: str):
        """Parse CSV transcript text into structured rows: start, end, text."""
        f = io.StringIO(csv_text.strip())
        reader = csv.DictReader(f)
        rows = []
        for r in reader:
            text = r["transcript"].strip()
            if text.startswith('"') and text.endswith('"'):
                text = text[1:-1]
            rows.append({
                "start": r["start_time"].strip(),
                "end": r["end_time"].strip(),
                "text": text
            })
        return rows

    def chunk_transcript_rows(rows, chunk_size=1200, overlap=200):
        """Combine transcript rows into chunks of ~chunk_size characters,
        keeping ~overlap characters of carry-over between chunks."""
        chunks = []
        current_text = ""
        current_start = None
        current_end = None
        current_rows = []

        for row in rows:
            piece = row["text"].strip()
            if not piece:
                continue
            if current_start is None:
                current_start = row["start"]
            if len(current_text) + len(piece) + 1 <= chunk_size:
                current_text += (" " + piece) if current_text else piece
                current_end = row["end"]
                current_rows.append(row)
            else:
                chunks.append({
                    "text": current_text.strip(),
                    "start": current_start,
                    "end": current_end
                })
                overlap_text = current_text[-overlap:] if overlap < len(current_text) else current_text
                current_text = (overlap_text + " " + piece).strip()
                current_start = current_rows[-1]["start"] if current_rows else row["start"]
                current_end = row["end"]
                current_rows = [row]

        if current_text:
            chunks.append({
                "text": current_text.strip(),
                "start": current_start,
                "end": current_end
            })
        return chunks

    def create_transcript_chunks(csv_text, chunk_size=1200, overlap=200):
        """Parse + chunk transcript; returns pandas DF with
        chunk_id/start/end/text/char_length."""
        rows = parse_transcript(csv_text)
        chunks = chunk_transcript_rows(rows, chunk_size, overlap)
        return pd.DataFrame([
            {
                "chunk_id": i,
                "start": c["start"],
                "end": c["end"],
                "char_length": len(c["text"]),
                "text": c["text"],
            }
            for i, c in enumerate(chunks)
        ])

    pdf_chunks = create_transcript_chunks(transcript_text)
    n_rows = len(pdf_chunks)
    df_chunks = spark.createDataFrame(pdf_chunks)

    # Video metadata row (same as the orphan notebook's cell 28)
    data = [Row(
        uid=Video_id,
        youtube_video_id=youtube_video_id,
        title=title,
        description=description,
        tags=tags
    )]
    df_video = spark.createDataFrame(data)

    # Join, tag uid, and rename columns to the table schema
    df_final = df_video.crossJoin(df_chunks)
    df_final = df_final.withColumn("uid", expr("concat(uid,'_',chunk_id)")) \
        .withColumnRenamed("start", "start_time") \
        .withColumnRenamed("end", "end_time") \
        .withColumnRenamed("text", "chunk_text")

    # Append to the Delta table
    df_final.write.format("delta").mode("append").saveAsTable("hackathon.youtube.videos_uploaded")
    print(f"Appended {n_rows} rows to hackathon.youtube.videos_uploaded")
except Exception as e:
    print("videos_uploaded write failed:", str(e)[:200])

# COMMAND ----------

