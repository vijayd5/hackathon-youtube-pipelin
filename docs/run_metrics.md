# Run Metrics (Rocky first upload)

Source: project notes, approximate.

- Video: `Rocky (2021) HDRip Single Part (640x360)` → YouTube ID `QnYsUcjO2Fg`
- Whisper `small` transcription: 105-min video, task ran ~86 min, ~$2.62 total ($0.25/chunk)
- Dispatcher: one-by-one launching, dry-run mode available, skip-if-uploaded flag via volume `uploaded.flag`
- Budget gate: `budget_gate` task, `Daily_DBU_limit` parameter (default 300)

## Known issues

- `budget_gate` filters `usage_unit='DBUs'` but `system.billing.usage` stores `'DBU'` — the gate never trips. Fix the filter before relying on it.
- MP4s without an audio stream fail task 01 (verify with ffprobe first).
