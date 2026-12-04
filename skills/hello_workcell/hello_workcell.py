#!/usr/bin/env python3
"""Hello Workcell skill.

A minimal, hardware-free starter skill for the Intrinsic SDK. It validates
its parameters, simulates a short workcell warm-up sequence, and reports
that the cell is ready. Use it as the template for a first real skill:
replace the simulated warm-up with perception / motion-planning calls once
Flowstate access is available.
"""

from absl import logging

from intrinsic.skills.python import skill_interface
from intrinsic.util.decorators import overrides
from skills.hello_workcell import hello_workcell_pb2 as hello_proto

_MAX_WARMUP_CYCLES = 100


class HelloWorkcell(skill_interface.Skill):
  """Greets the operator and simulates workcell warm-up cycles."""

  @overrides(skill_interface.Skill)
  def execute(
      self,
      request: skill_interface.ExecuteRequest[
          hello_proto.HelloWorkcellParams
      ],
      context: skill_interface.ExecuteContext,
  ) -> hello_proto.HelloWorkcellResult:
    params = request.params
    logging.info(f"Input params: {params}")

    if params.warmup_cycles < 0:
      raise skill_interface.SkillError(
          code=3,  # INVALID_ARGUMENT
          message="warmup_cycles must be >= 0",
      )
    if params.warmup_cycles > _MAX_WARMUP_CYCLES:
      raise skill_interface.SkillError(
          code=3,  # INVALID_ARGUMENT
          message=f"warmup_cycles must be <= {_MAX_WARMUP_CYCLES}",
      )

    operator = params.operator_name or "operator"
    for cycle in range(params.warmup_cycles):
      logging.info(f"Warm-up cycle {cycle + 1}/{params.warmup_cycles}")

    greeting = f"Hello {operator}, workcell is ready."
    logging.info(greeting)
    return hello_proto.HelloWorkcellResult(
        greeting=greeting,
        cycles_completed=params.warmup_cycles,
        ready=True,
    )
