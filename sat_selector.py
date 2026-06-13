from skyfield.api import load, wgs84
from datetime import timedelta

def load_tle_database(tle_url: str):
    satellites = load.tle_file(tle_url)
    return satellites


def find_reachable_satellites(
    satellites,
    observer,
    ts,
    min_el_deg: float,
    hours_ahead: float,
    max_results: int = 10,
):
    t0 = ts.now()
    t1 = ts.utc(t0.utc_datetime() + timedelta(hours=hours_ahead))

    reachable = []

    for sat in satellites:
        try:
            times, events = sat.find_events(
                observer,
                t0,
                t1,
                altitude_degrees=min_el_deg,
            )
        except Exception:
            continue

        if events.size == 0:
            continue


        for ti, ev in zip(times, events):
            # event code 1 = culmination (max elevation)
            if ev == 1:
                alt, _, _ = (sat - observer).at(ti).altaz()
                reachable.append({
                    "name": sat.name,
                    "norad": sat.model.satnum,
                    "max_el": alt.degrees,
                    "time": ti.utc_datetime(),
                })
                break

        if len(reachable) >= max_results:
            break

    return reachable


def select_best_satellite(reachable):

    if not reachable:
        return None

    best = max(reachable, key=lambda s: s["max_el"])
    return best["norad"]


def get_satellite_by_norad(satellites, norad_id: int):
    for sat in satellites:
        if sat.model.satnum == norad_id:
            return sat
    return None


def compute_az_el(satellite, observer, ts):
    t = ts.now()
    topocentric = (satellite - observer).at(t)
    alt, az, _ = topocentric.altaz()
    return az.degrees, alt.degrees


def create_observer(lat_deg: float, lon_deg: float, alt_m: float):
    return wgs84.latlon(lat_deg, lon_deg, elevation_m=alt_m)
