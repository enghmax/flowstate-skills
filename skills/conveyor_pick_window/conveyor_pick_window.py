#!/usr/bin/env python3
"""Conveyor pick-window feasibility skill.

Third prototype skill in Hazem's Intrinsic starter workspace. It checks
whether a robot can pick parts from a moving conveyor inside its reachable
window at the required rate, given belt speed, window length, part
spacing, cycle time, and vision latency. The math lives in window_core.py
(pure Python, unit-tested standalone); this wrapper only adapts proto
params/results and maps validation failures to SkillError. Once Flowstate
access is available, the plan pairs with perception (part detection and
tracking) and motion-planning skills from the Flowstate catalog.
"""

from absl import logging

from intrinsic.skills.python import skill_interface
from intrinsic.util.decorators import overrides
from skills.conveyor_pick_window import conveyor_pick_window_pb2 as window_proto
from skills.conveyor_pick_window import window_core


class ConveyorPickWindow(skill_interface.Skill):
  """Evaluates conveyor pick-window feasibility and throughput."""

  @overrides(skill_interface.Skill)
  def execute(
      self,
      request: skill_interface.ExecuteRequest[
          window_proto.ConveyorPickWindowParams
      ],
      context: skill_interface.ExecuteContext,
  ) -> window_proto.ConveyorPickWindowResult:
    params = request.params
    logging.info(f"Input params: {params}")

    try:
      plan = window_core.plan_pick_window(
          belt_speed_mps=params.belt_speed_mps,
          window_length_m=params.window_length_m,
          part_spacing_m=params.part_spacing_m,
          cycle_time_s=params.cycle_time_s,
          latency_s=params.latency_s,
          safety_margin_s=params.safety_margin_s,
      )
    except window_core.WindowError as err:
      raise skill_interface.SkillError(
          code=3,  # INVALID_ARGUMENT
          message=str(err),
      ) from err

    logging.info(
        "Window: %.2f s | margin=%.2f s | feasible=%s | max=%.1f picks/min",
        plan.window_time_s,
        plan.margin_s,
        plan.feasible,
        plan.max_picks_per_minute,
    )
    return window_proto.ConveyorPickWindowResult(
        window_time_s=plan.window_time_s,
        latest_start_s=plan.latest_start_s,
        margin_s=plan.margin_s,
        feasible=plan.feasible,
        max_picks_per_minute=plan.max_picks_per_minute,
        parts_in_window=plan.parts_in_window,
        required_belt_speed_mps=plan.required_belt_speed_mps,
    )
