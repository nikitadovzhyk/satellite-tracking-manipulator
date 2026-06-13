from math import copysign
import config

from config import (
    AZ_STEPS_PER_DEG,
    EL_STEPS_PER_DEG,
    EL_MIN_DEG,
    EL_MAX_DEG,
    MAX_AZ_STEP_DELTA,
    MAX_EL_STEP_DELTA,
)


def clamp(value, vmin, vmax):
    return max(vmin, min(value, vmax))


def shortest_angular_delta(target_deg, current_deg):
    """
    Computes shortest angular difference (degrees),
    handling wraparound at 360°.
    Result is in range [-180, +180].
    """
    delta = target_deg - current_deg
    if delta > 180:
        delta -= 360
    elif delta < -180:
        delta += 360
    return delta


def limit_step(delta_steps, max_steps):
    """
    Limits step delta magnitude.
    """
    if abs(delta_steps) > max_steps:
        return int(copysign(max_steps, delta_steps))
    return int(delta_steps)


# -------------------------------------------------
# DEG → STEP CONVERSION
# -------------------------------------------------

def az_deg_to_steps(delta_az_deg):
    return delta_az_deg * AZ_STEPS_PER_DEG


def el_deg_to_steps(delta_el_deg):
    return delta_el_deg * EL_STEPS_PER_DEG


# -------------------------------------------------
# MAIN MOTION PLANNER
# -------------------------------------------------

def plan_motion(
    current_az_deg,
    current_el_deg,
    target_az_deg,
    target_el_deg,
):
    """
    Computes safe step deltas to move from current
    az/el to target az/el.

    Returns:
        (delta_az_steps, delta_el_steps)
    """

    # ---- Clamp target to mechanical limits ----
    target_el_deg = clamp(target_el_deg, EL_MIN_DEG, EL_MAX_DEG)
    target_az_deg = target_az_deg % 360

    # ---- Compute angular deltas ----
    delta_az_deg = shortest_angular_delta(target_az_deg, current_az_deg)
    delta_el_deg = target_el_deg - current_el_deg

    # ---- Convert to steps ----
    delta_az_steps = az_deg_to_steps(delta_az_deg)
    delta_el_steps = el_deg_to_steps(delta_el_deg)

    # ---- Rate limiting (smooth motion) ----
    delta_az_steps = limit_step(delta_az_steps, MAX_AZ_STEP_DELTA)
    delta_el_steps = limit_step(delta_el_steps, MAX_EL_STEP_DELTA)

    return int(delta_az_steps), int(delta_el_steps)


# -------------------------------------------------
# POSITION UPDATE HELPER
# -------------------------------------------------

def update_position(
    current_az_deg,
    current_el_deg,
    delta_az_steps,
    delta_el_steps,
):
    """
    Updates estimated antenna position after motion.
    Useful for software-side position tracking.
    """

    new_az = current_az_deg + (delta_az_steps / AZ_STEPS_PER_DEG)
    new_el = current_el_deg + (delta_el_steps / EL_STEPS_PER_DEG)

    new_az = new_az % 360
    new_el = clamp(new_el, EL_MIN_DEG, EL_MAX_DEG)

    return new_az, new_el
