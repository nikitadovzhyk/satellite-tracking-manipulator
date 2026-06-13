# config.py

# ---- Station ----
LAT = 51.109
LON = 17.060
ALT = 131

# ---- Mechanical limits ----
EL_MIN_DEG = 57.0
EL_MAX_DEG = 90.0

# ---- Calibration ----
AZ_STEPS_PER_DEG = 8.3
EL_STEPS_PER_DEG = 3.86

# ---- Motion limits ----
MAX_AZ_STEP_DELTA = 50     # microsteps per update
MAX_EL_STEP_DELTA = 30

# ---- Tracking ----
MIN_TRACK_EL = 65.0
UPDATE_PERIOD = 1.0
REHOME_AFTER_TRACKS = 3
