#!/usr/bin/env python3
"""Pure pick-and-place planning logic.

Kept dependency-free (no Intrinsic SDK imports) so the planning math can be
unit-tested with plain Python before Flowstate access is available. The
skill wrapper in pick_place_planner.py maps these results onto the proto
types and turns PlannerError into a SkillError.

Plan shape (classic pick and place):
  move_to_pick_approach -> descend_to_pick -> grasp -> retreat ->
  move_to_place_approach -> descend_to_place -> release -> retreat

Horizontal travel happens at travel_height = max(pick.z, place.z) + clearance.
"""

import math
from dataclasses import dataclass

GRASP_TIME_S = 0.5
RELEASE_TIME_S = 0.5
MAX_CLEARANCE_M = 2.0
MAX_SPEED_MPS = 5.0


class PlannerError(ValueError):
  """Raised when planning parameters are invalid."""


@dataclass(frozen=True)
class Position:
  x: float
  y: float
  z: float


@dataclass(frozen=True)
class Plan:
  steps: tuple
  total_distance_m: float
  estimated_cycle_time_s: float
  travel_height_m: float


def _distance(a: Position, b: Position) -> float:
  return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)


def _validate(pick: Position, place: Position, clearance_m: float,
              travel_speed_mps: float, approach_speed_mps: float) -> None:
  for name, pos in (("pick_position", pick), ("place_position", place)):
    for axis, value in (("x", pos.x), ("y", pos.y), ("z", pos.z)):
      if not math.isfinite(value):
        raise PlannerError(f"{name}.{axis} must be finite, got {value}")
  if clearance_m <= 0:
    raise PlannerError("clearance_m must be > 0")
  if clearance_m > MAX_CLEARANCE_M:
    raise PlannerError(f"clearance_m must be <= {MAX_CLEARANCE_M}")
  if travel_speed_mps <= 0:
    raise PlannerError("travel_speed_mps must be > 0")
  if approach_speed_mps <= 0:
    raise PlannerError("approach_speed_mps must be > 0")
  if travel_speed_mps > MAX_SPEED_MPS or approach_speed_mps > MAX_SPEED_MPS:
    raise PlannerError(f"speeds must be <= {MAX_SPEED_MPS} m/s")
  if approach_speed_mps > travel_speed_mps:
    raise PlannerError("approach_speed_mps must be <= travel_speed_mps")
  if pick == place:
    raise PlannerError("pick_position and place_position must differ")


def plan_pick_place(pick: Position, place: Position, clearance_m: float,
                    travel_speed_mps: float,
                    approach_speed_mps: float) -> Plan:
  """Builds an ordered pick-and-place plan with distance/time estimates."""
  _validate(pick, place, clearance_m, travel_speed_mps, approach_speed_mps)

  travel_height = max(pick.z, place.z) + clearance_m
  pick_approach = Position(pick.x, pick.y, travel_height)
  place_approach = Position(place.x, place.y, travel_height)

  approach_distance = (
      _distance(pick_approach, pick)  # descend to pick
      + _distance(pick, pick_approach)  # retreat after grasp
      + _distance(place_approach, place)  # descend to place
      + _distance(place, place_approach)  # retreat after release
  )
  travel_distance = _distance(pick_approach, place_approach)
  total_distance = approach_distance + travel_distance

  cycle_time = (
      travel_distance / travel_speed_mps
      + approach_distance / approach_speed_mps
      + GRASP_TIME_S
      + RELEASE_TIME_S
  )

  steps = (
      "move_to_pick_approach",
      "descend_to_pick",
      "grasp",
      "retreat",
      "move_to_place_approach",
      "descend_to_place",
      "release",
      "retreat",
  )
  return Plan(
      steps=steps,
      total_distance_m=total_distance,
      estimated_cycle_time_s=cycle_time,
      travel_height_m=travel_height,
  )
