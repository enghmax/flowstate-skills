# Flowstate Skills — Intrinsic SDK prototypes

Python skills for [Intrinsic Flowstate](https://www.intrinsic.ai/flowstate), built with the [Intrinsic SDK](https://github.com/intrinsic-ai/sdk) while preparing for the Flowstate trusted-tester program.

**Author:** Hazem Harfoush — IT GM, AI & SAP Techno-functional Consultant (AMOC), Egypt.

## Skills

| Skill | What it does | Status |
|---|---|---|
| [`hello_workcell`](skills/hello_workcell/) | Minimal starter skill following the official SDK examples pattern: proto params, skill implementation, manifest, BUILD, and a unit test. Pure logic, no hardware dependency — a safe first step into the Flowstate skill model. | Test written against the SDK test utilities (runs under Bazel in an SDK workspace) |
| [`pick_place_planner`](skills/pick_place_planner/) | Pick-and-place planner: given pick/place positions, clearance, and speeds, it produces an ordered step plan (approach → descend → grasp → retreat → travel → descend → release → retreat) with travel-distance and cycle-time estimates. Planning math lives in `planner_core.py`, deliberately dependency-free so it can be unit-tested with plain Python before Flowstate access is available; the skill wrapper maps results onto the proto types. | 6 unit tests passing (`planner_core_test.py`) |
| [`conveyor_pick_window`](skills/conveyor_pick_window/) | Conveyor pick-window feasibility: given belt speed, reachable window length, part spacing, robot cycle time, and vision latency, it computes window time, latest safe cycle start, feasibility margin, sustainable picks per minute, and the belt speed that would make the cycle fit. Math lives in `window_core.py`, dependency-free and unit-tested with plain Python. | 6 unit tests passing (`window_core_test.py`) |
| [`grasp_pose_scorer`](skills/grasp_pose_scorer/) | Grasp-pose ranking for vision-guided pick-and-place: hard-rejects unreachable, too-wide, low-clearance, low-confidence or steep-angle candidate poses (keeping the reasons), then scores survivors 0..100 on gripper-width fit, clearance margin, approach angle, vision confidence, and travel distance, so a sequence tries the best grasp first and falls back in order. Math lives in `grasp_core.py`, dependency-free and unit-tested with plain Python. | 6 unit tests passing (`grasp_core_test.py`) |

## Run the planner tests (no Bazel needed)

```bash
PYTHONPATH=. python3 -m unittest skills.pick_place_planner.planner_core_test skills.conveyor_pick_window.window_core_test skills.grasp_pose_scorer.grasp_core_test -v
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

## فهرس تعليمي عربي (Arabic educational index)

كل ملفات المصدر في هذا المستودع موثقة بالعربية وفق معيار التوثيق التعليمي الاحترافي: ترويسة لكل ملف تشرح الغرض والسياق وتدفق التنفيذ، وdocstring لكل صنف ودالة بالمعاملات والوحدات والاستثناءات والتعقيد وأمثلة عددية، وتعليقات عربية على الثوابت والصيغ وحدود التحقق، وتوثيق لكل رسالة وحقل proto وهدف BUILD وحقل manifest.

مسار قراءة مقترح للمتعلم:

1. ابدأ بـ `skills/hello_workcell/` لفهم هيكل مهارة Flowstate الكامل (proto + تنفيذ + بيان + BUILD + اختبار) بأبسط منطق ممكن.
2. ثم `skills/pick_place_planner/planner_core.py` لفهم نمط «نواة حسابية بلا تبعيات + غلاف رقيق» وتخطيط الالتقاط والوضع.
3. ثم `skills/conveyor_pick_window/window_core.py` لتحليل جدوى الالتقاط من سير متحرك.
4. ثم `skills/grasp_pose_scorer/grasp_core.py` للرفض الصارم بأسبابه والتسجيل الموزون لأوضاع الإمساك.

ملاحظات حالة صادقة: النوى الحسابية الثلاث (`planner_core` و`window_core` و`grasp_core`) مختبرة محليًا ببايثون عادي (18 اختبارًا)؛ أغلفة Flowstate واختبار `hello_workcell` تحتاج بيئة Intrinsic SDK/Bazel ولم تُختبر محليًا هنا. مهارة `grasp_pose_scorer` نُشرت على GitHub في 2026-12-07 بموافقة حازم. التقرير الكامل للتوثيق والتحقق في حزمة التوثيق التعليمي: `educational-codebase/reports/flowstate-report-ar.md`.
