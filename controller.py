# controller.py
#
# Main controller:
# - selects satellites
# - tracks AZ/EL
# - plans motion
# - communicates with ESP32
# - handles re-selection and re-homing

import time
import serial
from skyfield.api import load

import config
import sat_selector
import motion_planner


# -------------------------------------------------
# ESP32 SERIAL CONFIG
# -------------------------------------------------
state = "IDLE"  
SERIAL_PORT = "COM7"        # CHANGE to your port
SERIAL_BAUD = 115200



# -------------------------------------------------
# STATE VARIABLES
# -------------------------------------------------

current_az_deg = 0.0
current_el_deg = config.EL_MIN_DEG

tracks_completed = 0
current_sat = None
current_sat_name = None

last_wait_print = 0


# -------------------------------------------------
# SERIAL HELPERS
# -------------------------------------------------

def send_move(delta_az_steps, delta_el_steps):
    """
    Sends incremental move command to ESP32.
    """
    try:
        cmd = f"MOVE AZ:{delta_az_steps},EL:{delta_el_steps}\n"
        ser.write(cmd.encode())
    except serial.SerialException:
        print("Serial write failed")

def send_home():
    """
    Requests homing on ESP32.
    """
    try:
        ser.write(b"HOME\n")
        print(">>> HOMING REQUESTED")
    except serial.SerialException:
        print("Serial write failed")


# -------------------------------------------------
# INITIALIZATION
# -------------------------------------------------

print("Opening serial connection...")
ser = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=1)
time.sleep(2)

send_home()
current_az_deg = 0.0
current_el_deg = config.EL_MIN_DEG

print("Loading timescale...")
ts = load.timescale()

print("Downloading TLE database...")
satellites = sat_selector.load_tle_database(
    "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle"
)
print(f"TLE loaded: {len(satellites)} satellites")

observer = sat_selector.create_observer(
    config.LAT, config.LON, config.ALT
)

print("Controller ready.\n")


# -------------------------------------------------
# MAIN LOOP
# -------------------------------------------------

try:
    while True:

        # -----------------------------------------
        # SATELLITE SELECTION
        # -----------------------------------------
        if state == "IDLE":
            print("Searching for reachable satellite...")

            reachable = sat_selector.find_reachable_satellites(
                satellites,
                observer,
                ts,
                min_el_deg=config.MIN_TRACK_EL,
                hours_ahead=0.025,
                max_results=10,
            )

            if not reachable:
                print("No upcoming passes. Waiting...")
                time.sleep(5)
                continue

            norad = sat_selector.select_best_satellite(reachable)

            if norad is None:
                time.sleep(5)
                continue

            current_sat = sat_selector.get_satellite_by_norad(satellites, norad)
            current_sat_name = current_sat.name

            print(f">>> Selected satellite: {current_sat_name}")
            state = "WAIT"
            continue



        # -----------------------------------------
        # COMPUTE AZ / EL
        # -----------------------------------------
        if state == "WAIT":

            az_deg, el_deg = sat_selector.compute_az_el(
                current_sat, observer, ts
            )

            # --- periodic status output ---
            now = time.time()
            if now - last_wait_print > 3:
                print(
                    f"[WAIT] {current_sat_name}: "
                    f"AZ={az_deg:.1f}°, "
                    f"EL={el_deg:.1f}° / "
                    f"needed {config.MIN_TRACK_EL}°"
                )
                last_wait_print = now
                

            # Pre-position azimuth, hold elevation low
            target_el = config.EL_MIN_DEG
            delta_az, delta_el = motion_planner.plan_motion(
                current_az_deg,
                current_el_deg,
                az_deg,
                target_el,
            )

            delta_az_deg = motion_planner.shortest_angular_delta(
                az_deg, current_az_deg
            )
            delta_az = int(delta_az_deg * config.AZ_STEPS_PER_DEG)
            delta_el = 0


            if delta_az or delta_el:
                send_move(delta_az, delta_el)
                current_az_deg, current_el_deg = motion_planner.update_position(
                    current_az_deg,
                    current_el_deg,
                    delta_az,
                    delta_el,
                )

            if el_deg >= config.MIN_TRACK_EL:
                print(f">>> Satellite {current_sat_name} is now reachable")
                state = "TRACK"

            time.sleep(config.UPDATE_PERIOD)
            continue


        if state == "TRACK":
            az_deg, el_deg = sat_selector.compute_az_el(
                current_sat, observer, ts
            )

            now = time.time()

            if now - last_wait_print > 1:
                print(
                    f"[TRACK] {current_sat_name}: "
                    f"AZ={az_deg:6.1f}°, "
                    f"EL={el_deg:5.1f}°"
                )
                last_wait_print = now

            if el_deg < config.MIN_TRACK_EL:
                print(f"Pass finished for {current_sat_name}")
                current_sat = None
                tracks_completed += 1
                state = "IDLE"

                if tracks_completed >= config.REHOME_AFTER_TRACKS:
                    send_home()
                    tracks_completed = 0
                    current_az_deg = 0.0
                    current_el_deg = config.EL_MIN_DEG

                time.sleep(2)
                continue

            delta_az, delta_el = motion_planner.plan_motion(
                current_az_deg,
                current_el_deg,
                az_deg,
                el_deg,
            )

            if delta_az or delta_el:
                send_move(delta_az, delta_el)
                current_az_deg, current_el_deg = motion_planner.update_position(
                    current_az_deg,
                    current_el_deg,
                    delta_az,
                    delta_el,
                )

            time.sleep(config.UPDATE_PERIOD)
            continue


except KeyboardInterrupt:
    print("\nController stopped.")
    ser.close()
