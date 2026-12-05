#!/usr/bin/env python3
"""Pure conveyor pick-window feasibility logic.

Kept dependency-free (no Intrinsic SDK imports) so the math can be
unit-tested with plain Python before Flowstate access is available. The
skill wrapper in conveyor_pick_window.py maps these results onto the proto
types and turns WindowError into a SkillError.

Question answered: can a robot pick parts off a moving conveyor inside the
reachable pick window, at the required rate? Given belt speed, window
length along the belt, part spacing, the robot's pick cycle time, and the
vision + reaction latency, compute:

  - time a part spends inside the window (window_time_s)
  - latest safe pick-start offset after detection (latest_start_s)
  - whether the cycle fits, with margin (feasible, margin_s)
  - maximum sustainable picks per minute and the buffer of parts that can
    be queued in the window
"""

import math
from dataclasses import dataclass

MAX_BELT_SPEED_MPS = 3.0
MAX_WINDOW_M = 5.0
MAX_CYCLE_TIME_S = 30.0


class WindowError(ValueError):
  """Raised when pick-window parameters are invalid."""


@dataclass(frozen=True)
class WindowPlan:
  window_time_s: float
  latest_start_s: float
  margin_s: float
  feasible: bool
  max_picks_per_minute: float
  parts_in_window: int
  required_belt_speed_mps: float


def _require_positive(name, value, maximum):
  if not math.isfinite(value) or value <= 0:
    raise WindowError(f"{name} must be a positive finite number, got {value}")
  if value > maximum:
    raise WindowError(f"{name}={value} exceeds sanity limit {maximum}")


def plan_pick_window(
    belt_speed_mps,
    window_length_m,
    part_spacing_m,
    cycle_time_s,
    latency_s,
    safety_margin_s,
):
  """Evaluate conveyor pick feasibility.

  A part is pickable while it travels the window. Detection happens at
  window entry; the robot may start its cycle after `latency_s` (vision +
  planning + reaction) and must finish the grasp-relevant portion before
  the part leaves, keeping `safety_margin_s` spare. The full cycle must
  also keep up with the part arrival rate (spacing / belt speed).
  """
  _require_positive("belt_speed_mps", belt_speed_mps, MAX_BELT_SPEED_MPS)
  _require_positive("window_length_m", window_length_m, MAX_WINDOW_M)
  _require_positive("part_spacing_m", part_spacing_m, MAX_WINDOW_M)
  _require_positive("cycle_time_s", cycle_time_s, MAX_CYCLE_TIME_S)
  if not math.isfinite(latency_s) or latency_s < 0:
    raise WindowError(f"latency_s must be >= 0, got {latency_s}")
  if not math.isfinite(safety_margin_s) or safety_margin_s < 0:
    raise WindowError(f"safety_margin_s must be >= 0, got {safety_margin_s}")
  if part_spacing_m > window_length_m and window_length_m < part_spacing_m:
    # Not an error: sparse parts simply mean at most one part in window.
    pass

  window_time_s = window_length_m / belt_speed_mps
  latest_start_s = window_time_s - cycle_time_s - safety_margin_s
  margin_s = latest_start_s - latency_s
  feasible = margin_s >= 0

  arrival_interval_s = part_spacing_m / belt_speed_mps
  # Sustainable rate is bounded by both the robot cycle and part arrivals.
  max_picks_per_minute = 60.0 / max(cycle_time_s, arrival_interval_s)
  parts_in_window = int(window_length_m // part_spacing_m) + 1

  # Belt speed at which the cycle exactly fits (margin zero).
  denom = latency_s + cycle_time_s + safety_margin_s
  required_belt_speed_mps = window_length_m / denom if denom > 0 else math.inf

  return WindowPlan(
      window_time_s=window_time_s,
      latest_start_s=latest_start_s,
      margin_s=margin_s,
      feasible=feasible,
      max_picks_per_minute=max_picks_per_minute,
      parts_in_window=parts_in_window,
      required_belt_speed_mps=required_belt_speed_mps,
  )
