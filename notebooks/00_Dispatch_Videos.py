# Databricks notebook source
# DBTITLE 1,Video dispatcher one by one
# MAGIC %md
# MAGIC # Video dispatcher — process files one by one
# MAGIC
# MAGIC Scans `/Volumes/hackathon/youtube/files/` for video folders (folder with a matching `{folder}.mp4`), skips anything already uploaded (`uploaded.flag`), then triggers the full pipeline job once per pending video — one at a time, waiting for each to finish before starting the next. A failure on one video is logged and the next video still runs. `dry_run=true` lists the plan without triggering anything.

# COMMAND ----------

# DBTITLE 1,Dispatcher widgets
#CHANGE_27NOV2026_dispatcher_widgets
# CHANGE REQUEST 5: dispatcher parameters.
dbutils.widgets.dropdown("dry_run", "true", ["true", "false"], "Dry run (list only, no processing)")
dbutils.widgets.text("email_id", "vijaykumar.oracle@gmail.com")
dbutils.widgets.dropdown("whisper_model", "auto", ["auto", "small", "medium", "large"], "Whisper model size passed to the pipeline")
dry_run = dbutils.widgets.get("dry_run") == "true"
email_id = dbutils.widgets.get("email_id")
whisper_model = dbutils.widgets.get("whisper_model")
print(f"dry_run={dry_run} | email_id={email_id} | whisper_model={whisper_model}")

# COMMAND ----------

# DBTITLE 1,Scan pending videos + dry-run exit
#CHANGE_27NOV2026_dispatcher_scan_pending_videos
# CHANGE REQUEST 5: discover every video folder with an mp4 and no uploaded.flag.
import os

BASE = "/Volumes/hackathon/youtube/files"

pending, done = [], []
for entry in sorted(os.listdir(BASE)):
    folder = os.path.join(BASE, entry)
    if not os.path.isdir(folder):
        continue
    if not os.path.exists(os.path.join(folder, f"{entry}.mp4")):
        continue  # not a video folder — no matching {Video_id}.mp4
    if os.path.exists(os.path.join(folder, "uploaded.flag")):
        done.append(entry)     # already uploaded -> never pick again (change request 3)
    else:
        pending.append(entry)

print("Already uploaded (skipped):", done if done else "none")
print(f"Pending videos: {len(pending)}")
print("Planned order (one by one):")
for i, v in enumerate(pending, 1):
    print(f"  {i}. {v}")

if dry_run:
    print("\nDRY RUN — no jobs will be triggered.")
    dbutils.notebook.exit(f"dry run complete: {len(pending)} pending, {len(done)} already uploaded")

# COMMAND ----------

# DBTITLE 1,Sequential one-by-one processing
#CHANGE_27NOV2026_dispatcher_sequential_processing
# CHANGE REQUEST 5: process pending videos ONE BY ONE — trigger the pipeline job per video,
# wait for it to finish, log the result, and always move on to the next video.
import time
from datetime import datetime, timezone
from databricks.sdk import WorkspaceClient

PIPELINE_JOB_ID = 359307775106102
LOG_FUSE = "/Workspace/Users/vijaykumar.oracle@gmail.com/Hackathon/Upload_Videos_To_Youtube/dispatch_log.md"
TERMINAL = ("TERMINATED", "SKIPPED", "INTERNAL_ERROR")

w = WorkspaceClient()

def log(line):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FUSE, "a", encoding="utf-8") as f:
        f.write(f"{stamp} UTC — {line}\n")
    print(line)

results = {}
for i, video in enumerate(pending, 1):
    log(f"=== video {i}/{len(pending)}: '{video}' — starting pipeline run ===")
    try:
        run = w.jobs.run_now(
            job_id=PIPELINE_JOB_ID,
            notebook_params={
                "Video_id": video,
                "whisper_model": whisper_model,
                "email_id": email_id,
            },
        )
        run_id = run.run_id
        log(f"triggered run {run_id} for '{video}' — waiting for completion")
        while True:
            r = w.jobs.get_run(run_id=run_id)
            if r.state.life_cycle_state.value in TERMINAL:
                break
            time.sleep(120)
        result = r.state.result_state.value if r.state.result_state else "UNKNOWN"
        results[video] = result
        log(f"'{video}' finished with result_state={result}")
    except Exception as e:
        results[video] = f"DISPATCH_ERROR: {e}"
        log(f"dispatch error on '{video}' (moving on to next video): {e}")

log(f"=== dispatch complete — {len(results)} video(s) processed: {results} ===")

# COMMAND ----------

