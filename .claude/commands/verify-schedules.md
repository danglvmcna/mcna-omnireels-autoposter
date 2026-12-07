Verify all scheduled queues across TikTok Studio, YouTube Shorts, Facebook DAV, and Facebook MCNA:

1. Run `python toolkit/verify_platforms.py --out-dir scratch/audit_proofs`.
2. Inspect `proof_tiktok_p1.png`, `proof_tiktok_p2.png`, `proof_youtube_shorts.png`, `proof_fb_dav_scheduled.png`, and `proof_fb_mcna_scheduled.png` visually.
3. Cross-check against `data/autoposter.db` recent `PostJob` & `PlatformPublishLog` rows and report any missing or mis-scheduled slots.
