# Databricks notebook source
# DBTITLE 1,Live monitor for task 2
# MAGIC %md
# MAGIC # Live monitor — task 2 (audio_to_transcript)
# MAGIC
# MAGIC Runs as a parallel task in the pipeline job: starts when task 1 completes (same moment task 2 starts), polls task-2 state every 5 minutes, appends status to log.md, and exits as soon as task 2 reaches a terminal state. Never fails the run.

# COMMAND ----------

# DBTITLE 1,Monitor task 2 live
#CHANGE_27NOV2026_live_task2_monitor
# CHANGE REQUEST 4: live monitor that starts exactly when task 2 starts (depends on video_to_audio)
# and runs in parallel, appending task-2 status to log.md until task 2 reaches a terminal state.
import time
from datetime import datetime, timezone
from databricks.sdk import WorkspaceClient

PIPELINE_JOB_ID = 359307775106102
LOG_FUSE = "/Workspace/Users/vijaykumar.oracle@gmail.com/Hackathon/Upload_Videos_To_Youtube/log.md"
POLL_SECONDS = 300   # poll every 5 minutes
MAX_MINUTES = 360    # 6h safety limit
TERMINAL = ("TERMINATED", "SKIPPED", "INTERNAL_ERROR")

w = WorkspaceClient()

def append_log(line):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FUSE, "a", encoding="utf-8") as f:
        f.write(f"### {stamp} UTC — live task-2 monitor\n- {line}\n")
    print(line)

def current_run():
    best = None
    for r in w.jobs.list_runs(job_id=PIPELINE_JOB_ID, active_only=True):
        if best is None or (r.start_time or 0) > (best.start_time or 0):
            best = r
    return best

def task2_state(run_id):
    run = w.jobs.get_run(run_id=run_id)
    for t in run.tasks:
        if t.task_key == "audio_to_transcript":
            return t.state.life_cycle_state.value, (t.start_time or 0)
    return None, 0

try:
    started = time.time()
    finished = False
    while (time.time() - started) / 60 < MAX_MINUTES:
        run = current_run()
        if run is None:
            append_log("no active pipeline run found — nothing to monitor, exiting")
            finished = True
            break
        state, t2_start = task2_state(run.run_id)
        if state is None:
            append_log(f"run {run.run_id}: task audio_to_transcript not started yet")
        elif state in ("PENDING", "RUNNING"):
            elapsed_min = (time.time() * 1000 - t2_start) / 60000 if t2_start else 0
            append_log(f"run {run.run_id}: audio_to_transcript {state}, elapsed {elapsed_min:.0f} min")
        else:
            append_log(f"run {run.run_id}: audio_to_transcript reached terminal state {state} — monitor exiting")
            finished = True
            break
        time.sleep(POLL_SECONDS)
    if not finished:
        append_log("monitor hit 6h safety limit — exiting")
except Exception as e:
    # The monitor must never fail the pipeline run — log and exit cleanly.
    print("monitor error (ignored):", e)
print("Monitor done.")

# COMMAND ----------

