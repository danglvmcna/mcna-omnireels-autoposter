Run the complete end-to-end MCNA weekly workflow:

1. Run `python toolkit/preflight_check.py` to confirm engines, fonts, FFmpeg, DB, and all 4 platform sessions are ready.
2. Check current date/time and query max `PostJob.id` in `data/autoposter.db`.
3. Select 7 weekly topics (Mon -> Sun) using `engines/video/topics.md` and `engines/carousel/topics.json`.
4. Draft a weekly JSON manifest in `scratch/week_manifest.json` modeled on `toolkit/templates/week_manifest.example.json` (applying safe same-day lead-time buffer >=35m if today's 11:30/18:30 already passed).
5. Run `python toolkit/build_week.py --manifest scratch/week_manifest.json --render-if-missing` and inspect sample `1.png` + `cover.png` visually.
6. Run `python toolkit/publish_week.py --manifest scratch/week_manifest.json --dry-run`, then execute sequentially without `--dry-run`.
7. If any platform fails, inspect cause and retry only failed logs with `--retry-failed`.
8. Run `python toolkit/verify_platforms.py --out-dir scratch/audit_proofs` and visually inspect every PNG proof before summarizing results.
