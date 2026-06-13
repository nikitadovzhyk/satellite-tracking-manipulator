from skyfield.api import load, EarthSatellite, wgs84
from datetime import datetime, timezone, timedelta
import time

def find_reachable_satellites(
    satellites,
    observer,
    ts,
    min_el_deg=55,
    hours_ahead=2,
    max_results=10
):
    """
    Returns a list of satellites that reach at least min_el_deg elevation
    within the next hours_ahead hours.
    """
    t0 = ts.now()
    t1 = ts.utc(
        t0.utc_datetime() + timedelta(hours=hours_ahead)
    )

    reachable = []

    print(f"\nSearching for satellites reaching ≥ {min_el_deg}° EL in next {hours_ahead}h...\n")

    for sat in satellites:
        try:
            times, events = sat.find_events(observer, t0, t1, altitude_degrees=min_el_deg)
        except Exception:
            continue

        if len(events) == 0:
            continue

        for ti, ev in zip(times, events):
            if ev == 1:
                alt, az, _ = (sat - observer).at(ti).altaz()
                reachable.append({
                    "name": sat.name,
                    "norad": sat.model.satnum,
                    "max_el": alt.degrees,
                    "time": ti.utc_datetime()
                })
                break

        if len(reachable) >= max_results:
            break

    return reachable

# USER CONFIGURATION
LAT = 51.109
LON = 17.060
ALT = 131

MANUAL_NORAD_ID = 0

# Update rate (seconds)
UPDATE_PERIOD = 1
ts = load.timescale()

tle_url = "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle"

print("Downloading TLE data...")
satellites = load.tle_file(tle_url)
print(f"Loaded {len(satellites)} satellites.")

observer = wgs84.latlon(LAT, LON, elevation_m=ALT)

reachable = find_reachable_satellites(
    satellites,
    observer,
    ts,
    min_el_deg=65,
    hours_ahead=0.05,
    max_results=10
)

print("\n=== REACHABLE SATELLITES ===")
for s in reachable:
    print(
        f"{s['name']} (NORAD {s['norad']}): "
        f"max EL {s['max_el']:.1f}° at {s['time']}"
    )

best = max(reachable, key=lambda s: s["max_el"])
if(MANUAL_NORAD_ID == 0):
    NORAD_ID = best["norad"]
    print(f"\nSelected satellite: {best['name']} ({NORAD_ID})")
else:
    NORAD_ID = MANUAL_NORAD_ID

for s in satellites:
    if s.model.satnum == NORAD_ID:
        sat = s
        break
print(f"Now tracking: {sat.name}")

print("\nStarting live tracking (Ctrl+C to stop)\n")

try:
    while True:
        t = ts.now()

        # Satellite relative to observer
        difference = sat - observer
        topocentric = difference.at(t)

        # Extract angles
        alt, az, distance = topocentric.altaz()

        az_deg = az.degrees
        el_deg = alt.degrees

        # Only print when satellite is above horizon
        if el_deg > 55:
            print(f"AZ = {az_deg:6.2f}°, EL = {el_deg:6.2f}°")
        else:
            print(f"Unreachable (EL = {el_deg:5.2f}°)")

        time.sleep(UPDATE_PERIOD)

except KeyboardInterrupt:
    print("\nTracking stopped.")
