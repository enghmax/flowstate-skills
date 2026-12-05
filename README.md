# Flowstate Skills — Intrinsic SDK prototypes

Python skills for [Intrinsic Flowstate](https://www.intrinsic.ai/flowstate), built with the [Intrinsic SDK](https://github.com/intrinsic-ai/sdk) while preparing for the Flowstate trusted-tester program.

**Author:** Hazem Harfoush — IT GM, AI & SAP Techno-functional Consultant (AMOC), Egypt.

## Skills

| Skill | What it does | Status |
|---|---|---|
| [`hello_workcell`](skills/hello_workcell/) | Minimal starter skill following the official SDK examples pattern: proto params, skill implementation, manifest, BUILD, and a unit test. Pure logic, no hardware dependency — a safe first step into the Flowstate skill model. | Test written against the SDK test utilities (runs under Bazel in an SDK workspace) |
| [`pick_place_planner`](skills/pick_place_planner/) | Pick-and-place planner: given pick/place positions, clearance, and speeds, it produces an ordered step plan (approach → descend → grasp → retreat → travel → descend → release → retreat) with travel-distance and cycle-time estimates. Planning math lives in `planner_core.py`, deliberately dependency-free so it can be unit-tested with plain Python before Flowstate access is available; the skill wrapper maps results onto the proto types. | 6 unit tests passing (`planner_core_test.py`) |
| [`conveyor_pick_window`](skills/conveyor_pick_window/) | Conveyor pick-window feasibility: given belt speed, reachable window length, part spacing, robot cycle time, and vision latency, it computes window time, latest safe cycle start, feasibility margin, sustainable picks per minute, and the belt speed that would make the cycle fit. Math lives in `window_core.py`, dependency-free and unit-tested with plain Python. | 6 unit tests passing (`window_core_test.py`) |

## Run the planner tests (no Bazel needed)

```bash
PYTHONPATH=. python3 -m unittest skills.pick_place_planner.planner_core_test skills.conveyor_pick_window.window_core_test -v
```

## Build with Bazel (inside an Intrinsic SDK workspace)

```bash
bazel test //skills/hello_workcell:hello_workcell_test
bazel build //skills/hello_workcell:hello_workcell_skill
bazel test //skills/pick_place_planner:planner_core_test
```

## Roadmap

1. **Now (pre-beta):** work through the official SDK example notebooks (dev environment → building solutions → World → Skills → sequencing, loops, retries); keep planner logic tested in plain Python.
2. **On Flowstate access:** create an Organization, connect the SDK, run both skills in workcell simulation.
3. **Next:** grow `hello_workcell` into a real use case (pick-and-place / assembly / quality inspection) with Perception and Motion Planning from the Flowstate catalog; wire `pick_place_planner` output into an executable skill sequence.

## References

- SDK: https://github.com/intrinsic-ai/sdk
- Examples: https://github.com/intrinsic-ai/sdk-examples
- Flowstate: https://www.intrinsic.ai/flowstate
- Trusted-tester program: https://www.intrinsic.ai/trusted-tester
