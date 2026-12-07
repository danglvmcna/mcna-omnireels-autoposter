Run full system preflight and test checks:

1. Run `python toolkit/preflight_check.py`.
2. Run `python -m pytest tests/test_media_pipeline.py tests/test_smart_scheduler_and_caption.py -v`.
3. Report environment readiness, bundled engine status, FFmpeg path, and session status for TikTok, YouTube, Facebook DAV, and Facebook MCNA.
