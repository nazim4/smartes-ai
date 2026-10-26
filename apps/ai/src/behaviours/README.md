Purpose: The alert rules. Four from the build plan (page 10) + unknown_night (face recognition).
Rules: fence_climb (HIGH), restricted_night (HIGH), loitering (MEDIUM), car_door (MEDIUM), unknown_night (MEDIUM).
Talks to: upstream - src/pipeline.py (TrackPoint history); downstream - alerts returned to the pipeline.
Tunable numbers sit at the top of each file.
