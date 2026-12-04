#!/usr/bin/env python3
"""Pick-and-place planner skill.

Second prototype skill in Hazem's Intrinsic starter workspace. It turns a
pick pose, a place pose, and speed/clearance parameters into an ordered
pick-and-place plan with distance and cycle-time estimates. The planning
math lives in planner_core.py (pure Python, unit-tested standalone); this
wrapper only adapts proto params/results and maps validation failures to
SkillError. Once Flowstate access is available, the plan steps map onto
perception + motion-planning skills from the Flowstate catalog.
"""

from absl import logging

from intrinsic.skills.python import skill_interface
from intrinsic.util.decorators import overrides
from skills.pick_place_planner import pick_place_planner_pb2 as planner_proto
from skills.pick_place_planner import planner_core


class PickPlacePlanner(skill_interface.Skill):
  """Plans a pick-and-place cycle and estimates its cost."""

  @overrides(skill_interface.Skill)
  def execute(
      self,
      request: skill_interface.ExecuteRequest[
          planner_proto.PickPlacePlannerParams
      ],
      context: skill_interface.ExecuteContext,
  ) -> planner_proto.PickPlacePlannerResult:
    params = request.params
    logging.info(f"Input params: {params}")

    pick = planner_core.Position(
        x=params.pick_position.x,
        y=params.pick_position.y,
        z=params.pick_position.z,
    )
    place = planner_core.Position(
        x=params.place_position.x,
        y=params.place_position.y,
        z=params.place_position.z,
    )
    try:
      plan = planner_core.plan_pick_place(
          pick=pick,
          place=place,
          clearance_m=params.clearance_m,
          travel_speed_mps=params.travel_speed_mps,
          approach_speed_mps=params.approach_speed_mps,
      )
    except planner_core.PlannerError as err:
      raise skill_interface.SkillError(
          code=3,  # INVALID_ARGUMENT
          message=str(err),
      ) from err

    logging.info(
        "Plan: %s | distance=%.3f m | cycle=%.2f s | travel_height=%.3f m",
        " -> ".join(plan.steps),
        plan.total_distance_m,
        plan.estimated_cycle_time_s,
        plan.travel_height_m,
    )
    return planner_proto.PickPlacePlannerResult(
        steps=list(plan.steps),
        total_distance_m=plan.total_distance_m,
        estimated_cycle_time_s=plan.estimated_cycle_time_s,
        travel_height_m=plan.travel_height_m,
    )
