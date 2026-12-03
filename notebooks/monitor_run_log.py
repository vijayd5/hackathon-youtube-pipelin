# Databricks notebook source
# DBTITLE 1,Append run status to log.md
# MAGIC %md
# MAGIC # Monitor run 300902958098211 → log.md
# MAGIC
# MAGIC Appends a status entry for job run 300902958098211 to `log.md` in this folder. Pauses its own job when the run reaches a terminal state. Runs on serverless every 10 minutes.

# COMMAND ----------

# DBTITLE 1,Append run status to log.md
# Append job run status to log.md; pause this job when the run ends
from datetime import datetime, timezone
from databricks.sdk import WorkspaceClient

RUN_ID = 300902958098211                      # monitored pipeline run
MONITOR_NAME = "Monitor Rocky run - log.md"    # this notebook's job name
LOG_PATH = "/Users/vijaykumar.oracle@gmail.com/Hackathon/Upload_Videos_To_Youtube/log.md"

w = WorkspaceClient()
run = w.jobs.get_run(run_id=RUN_ID)
now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
overall = run.state.life_cycle_state.value

lines = [f"### {now} UTC — run {RUN_ID}: {overall}"]
for t in run.tasks:
    dur_ms = t.execution_duration or 0
    lines.append(f"- {t.task_key}: {t.state.life_cycle_state.value} ({dur_ms / 1000:.0f}s)")

# detail: elapsed time + progress estimate for the transcription task
import time, glob
AUDIO_SECONDS = 7221.4  # Rocky audio duration (ffprobe)
FOLDER = "/Volumes/hackathon/youtube/files/Rocky (2021) HDRip Single Part (640x360)"

for t in run.tasks:
    if t.task_key == "audio_to_transcript" and t.start_time:
        elapsed_s = (time.time() * 1000 - t.start_time) / 1000
        if t.state.life_cycle_state.value == "RUNNING":
            # whisper-small on CPU assumed 0.5-2x realtime (unverified estimate)
            hi_s, lo_s = AUDIO_SECONDS * 2.0, AUDIO_SECONDS * 0.5
            pct_lo = min(100.0, elapsed_s / hi_s * 100)
            pct_hi = min(100.0, elapsed_s / lo_s * 100)
            lines.append(f"- audio_to_transcript elapsed {elapsed_s / 60:.0f} min — est. progress {pct_lo:.0f}–{pct_hi:.0f}% (0.5–2× realtime, unverified)")

# detail: chunk progress (future parallel design writes chunk_* files)
chunk_files = glob.glob(f"{FOLDER}/chunk_*.wav")
if chunk_files:
    done = glob.glob(f"{FOLDER}/chunk_*_transcript.txt")
    lines.append(f"- chunks: {len(done)}/{len(chunk_files)} transcribed")

total_transcripts = glob.glob(f"{FOLDER}/*_transcript.txt")
if total_transcripts:
    lines.append(f"- final transcript present: {len(total_transcripts)} file(s)")

if overall in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
    result = run.state.result_state.value if run.state.result_state else "UNKNOWN"
    lines.append(f"- **FINAL: run ended with result_state={result}** — monitoring paused.")

# append this entry via the /Workspace FUSE mount
LOG_FUSE = "/Workspace" + LOG_PATH
try:
    with open(LOG_FUSE, "r", encoding="utf-8") as f:
        existing = f.read()
except FileNotFoundError:
    existing = "# Run log — Hackathon YouTube Pipeline (job 359307775106102)\n\nMonitors run 300902958098211 (Rocky). Entry appended every 10 minutes.\n"

with open(LOG_FUSE, "a", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(lines[0])

# terminal state -> pause this monitoring job so it stops firing
if overall in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
    try:
        for j in w.jobs.list():
            if j.settings and j.settings.name == MONITOR_NAME:
                w.api_client.do("POST", f"/api/2.1/jobs/pause/{j.job_id}")
                print("Monitoring job paused:", j.job_id)
                break
    except Exception as e:
        print("Could not pause monitoring job:", e)
print("Done.")

# COMMAND ----------

