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
# MAGIC ###openai library install and restart of python

# COMMAND ----------

#openai
%pip install openai

# COMMAND ----------

# MAGIC %restart_python

# COMMAND ----------

# Create a widget to input the video ID and retrieve its value
dbutils.widgets.text("Video_id", "")
Video_id = dbutils.widgets.get("Video_id")
print(f"Video ID received: {Video_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ###construct file paths

# COMMAND ----------

# Construct file paths for transcript and output metadata based on video ID
transcript_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_transcript.txt"
output_metadata_path = f"/Volumes/hackathon/youtube/files/{Video_id}/{Video_id}_metadata.json"

# COMMAND ----------

# MAGIC %md
# MAGIC ###Read the transcript

# COMMAND ----------

# Read the transcript text file for the given video ID
with open(transcript_path, "r") as file:
    transcript_text = file.read()
print (transcript_text)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Generate a YouTube video description 

# COMMAND ----------

# DBTITLE 1,Generate a YouTube video description
from openai import OpenAI
import os

# How to get your Databricks token: https://docs.databricks.com/en/dev-tools/auth/pat.html
# DATABRICKS_TOKEN = os.environ.get('DATABRICKS_TOKEN')
# Alternatively in a Databricks notebook you can use this:
DATABRICKS_TOKEN = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()

# Generate a YouTube video description using the transcript and a Databricks LLM endpoint
client = OpenAI(
    api_key=DATABRICKS_TOKEN,
    #FIX_27NOV2026_openai_legacy_route_to_unity_gateway
    base_url="https://dbc-cce953ec-20db.cloud.databricks.com/ai-gateway/mlflow/v1"
)

response = client.chat.completions.create(
    model="system.ai.gpt-oss-120b",  #FIX_27NOV2026_legacy_databricks_model_name
    messages=[
        {
            "role": "system",
            "content": """You are an assistant to generate Description for a youtube video based on provided transcript of the video.
            The provided transcript will have start time in minutes:seconds, end time in minutes:seconds and the transcript text as comma sepereated values.

            Generated description should be simple text without any markdown and should have the following sections:
            1. Introduction -> Provide a brief introduction to the topic
            2. Chapters -> Devide the entire video into logical sections/chapters.
            Any chapter shall not be less than 1 minute. There shall not be more than 5 chapters.
            For each section/chapter,provide a list of chapters in following format:

            00:00 Name of Chapter 1
            03:04 Name of Chapter 2
            05:00 Name of Chapter 3
            07:00 Name of Chapter 4
            10:00 Name of Chapter 5

            3. Put a message to like,comment and subscribe to the channel
            4. Put 4 tags with #tag1 #tag2 #tga3 #tag4

            Output shall not contain section headings like Introduction, Chapters, Conclusion, etc.
            """
        },
        {
            "role": "user",
            "content": transcript_text
        }
    ],
    max_tokens=5000
)

print(response.choices[0].message.content)

# COMMAND ----------

# MAGIC %md
# MAGIC ###escription text from the model response

# COMMAND ----------

# DBTITLE 1,Extract description from model response
# Extract the generated description text from the model response
description = response.choices[0].message.content
print(description)

# COMMAND ----------

# MAGIC %md
# MAGIC ###Generate a YouTube video title

# COMMAND ----------

# DBTITLE 1,Generate a YouTube video title
from openai import OpenAI
import os

# Generate a YouTube video title using the description and a Databricks LLM endpoint
# How to get your Databricks token: https://docs.databricks.com/en/dev-tools/auth/pat.html
# DATABRICKS_TOKEN = os.environ.get('DATABRICKS_TOKEN')
# Alternatively in a Databricks notebook you can use this:
DATABRICKS_TOKEN = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()

client = OpenAI(
    api_key=DATABRICKS_TOKEN,
    #FIX_27NOV2026_openai_legacy_route_to_unity_gateway
    base_url="https://dbc-cce953ec-20db.cloud.databricks.com/ai-gateway/mlflow/v1"
)

response = client.chat.completions.create(
    model="system.ai.gpt-oss-120b",  #FIX_27NOV2026_legacy_databricks_model_name
    messages=[
        {
            "role": "system",
            "content": """You are an assistant to generate Title for a youtube video based on provided description of the video.
            The provided description will have Introduction, Chapters, Conclusion and other sections.
            Generated title should be simple text without any markdown.
            The title should be short and catchy and should be related to the description.
            The title should not contain any hashtags or mentions.
            The title should not contain any section headings like Introduction, Chapters, Conclusion, etc.
            """
        },
        {
            "role": "user",
            "content": description
        }
    ],
    max_tokens=5000
)

print(response.choices[0].message.content)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Extract Title from model response

# COMMAND ----------

# DBTITLE 1,Extract Title from model response
# Extract the generated title text from the model response
title = response.choices[0].message.content
print(title)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Generate SEO tags

# COMMAND ----------

# DBTITLE 1,Generate SEO tags
from openai import OpenAI
import os

# How to get your Databricks token: https://docs.databricks.com/en/dev-tools/auth/pat.html
# DATABRICKS_TOKEN = os.environ.get('DATABRICKS_TOKEN')
# Alternatively in a Databricks notebook you can use this:
DATABRICKS_TOKEN = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()

# Generate SEO tags for the YouTube video using the description and a Databricks LLM endpoint
client = OpenAI(
    api_key=DATABRICKS_TOKEN,
    #FIX_27NOV2026_openai_legacy_route_to_unity_gateway
    base_url="https://dbc-cce953ec-20db.cloud.databricks.com/ai-gateway/mlflow/v1"
)

response = client.chat.completions.create(
    model="system.ai.gpt-oss-120b",  #FIX_27NOV2026_legacy_databricks_model_name
    messages=[
        {
            "role": "system",
            "content": """You are an assistant to generate SEO tags for a youtube video.
            You will be provided a description of the video with sections like Introduction, Chapters etc.
            Based on thsi desciption generate the seo tags a simple comma seperated string without any markdown.
            The seo tags should be related to the description and should be short and catchy.
            The seo tags should not contain any hashtags or mentions.
            The total lenght of all tags shall not exceed 450 characters
            """
        },
        {
            "role": "user",
            "content": description
        }
    ],
    max_tokens=5000
)

print(response.choices[0].message.content)

# COMMAND ----------

# MAGIC %md
# MAGIC ### get seo tags from model response

# COMMAND ----------

# DBTITLE 1,get seo tags from model response
# Extract the generated SEO tags from the model response
tags = response.choices[0].message.content
print(tags)

# COMMAND ----------

# MAGIC %md
# MAGIC ###dictionary to store the video details 

# COMMAND ----------

# Create a dictionary to store the video title, description, and tags
video_metadata = {
    "title": title,
    "description": description, "tags": tags
}

# COMMAND ----------

# MAGIC %md
# MAGIC ### Generate JSON file as per path from video_metadata

# COMMAND ----------

# Save the video metadata dictionary to a JSON file at the specified output path
import json
with open(output_metadata_path, "w") as f:
    json.dump(video_metadata, f)