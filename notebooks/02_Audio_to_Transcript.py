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
# MAGIC #Install Whisper, torch, and ffmpeg 

# COMMAND ----------

# Install Whisper, torch, and ffmpeg dependencies
# Uses pip to install required packages
%pip install moviepy openai-whisper




# COMMAND ----------

# MAGIC %restart_python

# COMMAND ----------

#%pip install git+https://github.com/openai/whisper.git

%pip install torch imageio[ffmpeg]


# COMMAND ----------

# MAGIC %restart_python

# COMMAND ----------

# MAGIC %md
# MAGIC # Video_id widget get

# COMMAND ----------

# DBTITLE 1,Watermark widget cell
#CHANGE_27NOV2026_whisper_model_widget_param
# Set up Databricks widgets: video_id + whisper model size (job can pass auto/small/medium/large)
dbutils.widgets.text("Video_id", "")
Video_id = dbutils.widgets.get("Video_id")
print(f"Video ID received: {Video_id}")

# Whisper model size: 'auto' picks by wav file size (<=40MB -> small, >40MB -> large);
# or pass small/medium/large explicitly to override
dbutils.widgets.dropdown("whisper_model", "auto", ["auto", "small", "medium", "large"], "Whisper model size")
whisper_model = dbutils.widgets.get("whisper_model")
ALLOWED_MODELS = {"auto", "small", "medium", "large"}
if whisper_model not in ALLOWED_MODELS:
    raise ValueError(f"whisper_model must be one of {sorted(ALLOWED_MODELS)}, got '{whisper_model}'")
print(f"Whisper model (requested): {whisper_model}")

# COMMAND ----------

# MAGIC %md
# MAGIC #wav path setting

# COMMAND ----------

# Construct path to the .wav file based on Video_id
wav_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}.wav"

# COMMAND ----------

# MAGIC %md
# MAGIC #environment setting

# COMMAND ----------

# Set up ffmpeg binary and environment for Whisper
# Finds ffmpeg binary and configures environment variables
import os, imageio_ffmpeg, whisper

# get actual ffmpeg binary path
ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
print("FFmpeg binary found at:", ffmpeg_path)

# Force Whisper to use this exact binary
os.environ["FFMPEG_BINARY"] = ffmpeg_path
os.environ["PATH"] += os.pathsep + os.path.dirname(ffmpeg_path)

# Optional: verify within Python (not shell)
from subprocess import run, PIPE
print(run([ffmpeg_path, "-version"], stdout=PIPE, text=True).stdout.split("\n")[0])

# COMMAND ----------

# MAGIC %md
# MAGIC #Whisper & ffmpeg patch

# COMMAND ----------

# The following cell monkey-patches the Whisper library to utilize the explicit `ffmpeg` binary for audio processing.
#  This modification ensures that the correct version of `ffmpeg` is used, which can be crucial for compatibility and performance. 
# After the patching, the cell proceeds to load the Whisper model and transcribe the provided audio file, converting the spoken content into text.

import os
import whisper
import imageio_ffmpeg
import subprocess
from pathlib import Path


# Monkey-patch Whisper to use explicit ffmpeg binary and run transcription
# Loads Whisper model and transcribes audio

# Get ffmpeg binary path from imageio
ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
print("✅ Using ffmpeg binary:", ffmpeg_path)

# Monkey-patch Whisper’s internal audio load to call full ffmpeg path
import whisper.audio

def custom_load_audio(file: str, sr: int = 16000):
    """
    Replacement for whisper.audio.load_audio that uses explicit ffmpeg path.
    """
    cmd = [
        ffmpeg_path,
        "-nostdin",
        "-threads", "0",
        "-i", file,
        "-f", "s16le",
        "-ac", "1",
        "-acodec", "pcm_s16le",
        "-ar", str(sr),
        "-"
    ]
    out = subprocess.run(cmd, capture_output=True, check=True)
    import numpy as np
    import io
    return np.frombuffer(out.stdout, np.int16).astype(np.float32) / 32768.0
    # end of custom_load_audio

# Replace the default Whisper load_audio with ours
whisper.audio.load_audio = custom_load_audio



# COMMAND ----------

# MAGIC %md
# MAGIC ## chunks - list of timestamped segment dictionaries

# COMMAND ----------

# DBTITLE 1,Watermark model-load cell
#CHANGE_27NOV2026_whisper_auto_size_by_wav_40MB
# Now load model and transcribe
# 'auto' resolves by wav file size: <=40MB -> small, >40MB -> large
import os
if not os.path.exists(wav_path):
    raise FileNotFoundError(f"wav file not found: {wav_path}")
wav_size_mb = os.path.getsize(wav_path) / (1024 * 1024)

if whisper_model == "auto":
    resolved_model = "small" if wav_size_mb <= 40 else "large"
    print(f"wav file is {wav_size_mb:.1f} MB (threshold 40 MB) -> auto-selected model: {resolved_model}")
else:
    resolved_model = whisper_model
    print(f"wav file is {wav_size_mb:.1f} MB -> using explicit model: {resolved_model}")

model = whisper.load_model(resolved_model)
result = model.transcribe(wav_path, fp16=False)

print("\n📝 Transcript:\n", result["text"])

# COMMAND ----------

# MAGIC %md
# MAGIC ## transribe sentences with timestamps & output as CSV str

# COMMAND ----------

# Segment transcript into sentences with timestamps and output as CSV string
# Converts segment-level transcript to sentence-level with timestamps
import re
import pandas as pd

# result = model.transcribe(wav_path, fp16=False)
segments = result["segments"]

sentence_level = []
current_text = []
current_start = None
current_end = None

# sentence enders
ENDERS = re.compile(r'[.?!]\s*$')

for seg in segments:
    seg_text = seg["text"].strip()
    seg_start = seg["start"]
    seg_end = seg["end"]

    if current_start is None:
        current_start = seg_start

    current_text.append(seg_text)
    current_end = seg_end

    # if this segment looks like it ends a sentence, flush
    if ENDERS.search(seg_text):
        sentence_level.append({
            "start": int(current_start),
            "end": int(current_end),
            "text": " ".join(current_text).strip()
        })
        # reset
        current_text = []
        current_start = None
        current_end = None

# leftover (last sentence without punctuation)
if current_text:
    sentence_level.append({
        "start": int(current_start),
        "end": int(current_end),
        "text": " ".join(current_text).strip()
    })

# df_sentences = pd.DataFrame(sentence_level)
# display(df_sentences)
csv_string = pd.DataFrame(sentence_level).rename(columns={
    "start": "start_seconds",
    "end": "end_seconds",
    "text": "transcript"
}).to_csv(index=False)
print(csv_string)

# COMMAND ----------

# MAGIC %md
# MAGIC ## format csv string min:sec

# COMMAND ----------

# Format timestamps as minutes:seconds and prepare CSV string
# Converts seconds to mm:ss format and prepares CSV
df = pd.DataFrame(sentence_level)
df["start_minutes"] = df["start"].apply(lambda s: f"{s//60}:{s%60:02d}")
df["end_minutes"] = df["end"].apply(lambda s: f"{s//60}:{s%60:02d}")
csv_string = df.rename(columns={
    "start_minutes": "start_time",
    "end_minutes": "end_time",
    "text": "transcript"
})[["start_time", "end_time", "transcript"]].to_csv(index=False)

# COMMAND ----------

# Print the CSV string for inspection
print(csv_string)

# COMMAND ----------

# MAGIC %md
# MAGIC ## save csv as the output _transcript.txt

# COMMAND ----------

# DBTITLE 1,Save CSV as transcript.txt output
#FIX_27NOV2026_removed_accidental_paste_junk
# Save the CSV string to a transcript text file
with open(wav_path.replace(".wav", "_transcript.txt"), "w") as f:
    f.write(csv_string)