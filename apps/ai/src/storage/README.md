Purpose: Save alert snapshots and the short video clip, return public URLs.
Drivers: local_disk.py (dev/demo, served at /files) or r2.py (Cloudflare R2, production). Pick with STORAGE_DRIVER.
Talks to: upstream - src/orchestrator.py on each alert; downstream - disk or R2 bucket.
