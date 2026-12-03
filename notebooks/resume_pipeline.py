# Databricks notebook source
# DBTITLE 1,Resume after budget sleep
# MAGIC %md
# MAGIC # Resume after budget sleep
# MAGIC
# MAGIC Runs daily. If no sleep state exists, exits immediately. If the pipeline has been sleeping for ≥24h, repair-runs the original pipeline run (re-runs the gate, then tasks 3–5), clears the state, and pauses itself.

# COMMAND ----------

# DBTITLE 1,Resume logic
# Resume after budget sleep: repair-run the pipeline 24h after it went to sleep
import json, os
from datetime import datetime, timezone, timedelta
from databricks.sdk import WorkspaceClient

STATE_PATH = "/Workspace/Users/vijaykumar.oracle@gmail.com/Hackathon/Upload_Videos_To_Youtube/sleep_state.json"
RESUME_JOB_NAME = "Hackathon resume after budget sleep"

if not os.path.exists(STATE_PATH):
    print("No sleep state — nothing to resume.")
else:
    with open(STATE_PATH) as f:
        state = json.load(f)
    sleep_start = datetime.fromisoformat(state["sleep_start"])
    elapsed = datetime.now(timezone.utc) - sleep_start
    print(f"Sleep started {sleep_start.isoformat()} ({elapsed.total_seconds() / 3600:.1f}h ago, burn {state.get('burn')} > limit {state.get('limit')})")
    if elapsed < timedelta(days=1):
        print("Still sleeping — will check again on the next scheduled run.")
    else:
        w = WorkspaceClient()
        w.api_client.do(
            "POST",
            "/api/2.1/jobs/runs/repair",
            body={"run_id": state["run_id"], "rerun_all_failed_tasks": True},
        )
        print("Repair-run triggered for pipeline run", state["run_id"])
        os.remove(STATE_PATH)
        # pause self so it stops firing daily
        for j in w.jobs.list():
            if j.settings and j.settings.name == RESUME_JOB_NAME:
                w.api_client.do("POST", f"/api/2.1/jobs/pause/{j.job_id}")
                print("Resume job paused:", j.job_id)
                break
print("Done.")