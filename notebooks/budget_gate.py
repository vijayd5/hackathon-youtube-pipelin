# Databricks notebook source
# DBTITLE 1,Budget gate
# MAGIC %md
# MAGIC ## Budget gate
# MAGIC
# MAGIC Runs after audio_to_transcript. If today's DBU burn (recorded + estimated transcription cost) exceeds the `Daily_DBU_limit` widget, it writes a sleep state, re-enables the resume job, and **fails** — so tasks 3–5 are skipped instead of burning DBUs. The resume job repair-runs the pipeline ~24h later.

# COMMAND ----------

# DBTITLE 1,Budget gate logic
# Budget gate: put the pipeline to sleep for a day if today's DBU burn exceeds the limit
import json, time
from datetime import datetime, timezone
from databricks.sdk import WorkspaceClient

PIPELINE_JOB_ID = 359307775106102
STATE_PATH = "/Workspace/Users/vijaykumar.oracle@gmail.com/Hackathon/Upload_Videos_To_Youtube/sleep_state.json"
RESUME_JOB_NAME = "Hackathon resume after budget sleep"
EST_DBU_PER_HOUR = 0.4  # approx serverless DBU/hr for the transcription task (unverified)

dbutils.widgets.text("Daily_DBU_limit", "10.0")
limit = float(dbutils.widgets.get("Daily_DBU_limit"))

# 1) recorded DBUs today (billing table lags ~1h)
row = spark.sql(
    "SELECT COALESCE(SUM(usage_quantity), 0) AS dbus FROM system.billing.usage "
    "WHERE usage_unit = 'DBUs' AND usage_date = current_date()"
).first()
recorded_dbus = float(row["dbus"])

# 2) estimated transcription cost from the current pipeline run (only if it ended within the last 24h)
now_ms = time.time() * 1000
w = WorkspaceClient()
active_runs = list(w.jobs.list_runs(job_id=PIPELINE_JOB_ID, active_only=True, expand_tasks=True))
active_run = active_runs[0] if active_runs else None
est_task2_dbus = 0.0
if active_run:
    for t in (active_run.tasks or []):
        if t.task_key == "audio_to_transcript" and t.end_time and (now_ms - t.end_time) < 86_400_000:
            est_task2_dbus = ((t.execution_duration or 0) / 3_600_000) * EST_DBU_PER_HOUR

total_burn = recorded_dbus + est_task2_dbus
print(f"Recorded today: {recorded_dbus:.2f} DBU + est. transcription: {est_task2_dbus:.2f} DBU = {total_burn:.2f} (limit {limit})")

if total_burn > limit:
    state = {
        "run_id": active_run.run_id if active_run else None,
        "sleep_start": datetime.now(timezone.utc).isoformat(),
        "burn": round(total_burn, 2),
        "limit": limit,
    }
    with open(STATE_PATH, "w") as f:
        json.dump(state, f)
    try:
        for j in w.jobs.list():
            if j.settings and j.settings.name == RESUME_JOB_NAME:
                w.api_client.do("POST", f"/api/2.1/jobs/unpause/{j.job_id}")
                print("Resume job re-enabled:", j.job_id)
                break
    except Exception as e:
        print("Could not re-enable resume job:", e)
    raise ValueError(
        f"Daily DBU limit exceeded ({total_burn:.2f} > {limit}) — pipeline sleeping for 1 day. "
        "Tasks 3-5 skipped; the resume job will repair-run the pipeline after 24h."
    )
print("Budget OK — proceeding to tasks 3-5.")