# Flowstate Skills — prototypes by Hazem Harfoush

Prototype Python skills for the [Intrinsic SDK](https://github.com/intrinsic-ai/sdk) / Flowstate, modeled on the official [sdk-examples](https://github.com/intrinsic-ai/sdk-examples). Built while evaluating Flowstate for a **vision-guided pick-and-place workcell** — starting in simulation and progressing toward a physical cell.

## Skills

- **`skills/hello_workcell/`** — workcell readiness skill: pure-logic checks that a workcell is ready to run, following the official examples' structure (proto + skill + manifest + BUILD + test).
- **`skills/pick_place_planner/`** — pick-and-place cycle planner: produces an ordered approach → descend → grasp → retreat → travel → place → release plan with distance and cycle-time estimates and parameter validation. Planning logic lives in `planner_core.py` (dependency-free) and is covered by 6 unit tests:

```bash
python3 -m unittest skills.pick_place_planner.planner_core_test
```

## Roadmap

1. Run both skills inside a Flowstate workcell simulation once trusted-tester access lands.
2. Extend `pick_place_planner` with Flowstate catalog perception and motion-planning skills for vision-guided grasping.
3. Turn `hello_workcell` into a pre-cycle readiness gate for the pick-and-place cell.

## References

- SDK: https://github.com/intrinsic-ai/sdk
- Examples: https://github.com/intrinsic-ai/sdk-examples
- Flowstate: https://www.intrinsic.ai/flowstate

Author: Hazem Harfoush — IT GM, AI & SAP Techno-functional Consultant, AMOC (Egypt).
