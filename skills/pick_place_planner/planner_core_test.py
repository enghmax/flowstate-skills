import unittest

from skills.pick_place_planner import planner_core


class PlannerCoreTest(unittest.TestCase):

  def _plan(self, **overrides):
    args = dict(
        pick=planner_core.Position(0.0, 0.0, 0.1),
        place=planner_core.Position(0.4, 0.0, 0.1),
        clearance_m=0.2,
        travel_speed_mps=1.0,
        approach_speed_mps=0.25,
    )
    args.update(overrides)
    return planner_core.plan_pick_place(**args)

  def test_plan_steps_and_height(self):
    plan = self._plan()
    self.assertEqual(plan.steps[0], "move_to_pick_approach")
    self.assertEqual(plan.steps[-1], "retreat")
    self.assertEqual(len(plan.steps), 8)
    # travel height = max(z) + clearance = 0.1 + 0.2
    self.assertAlmostEqual(plan.travel_height_m, 0.3)

  def test_distance_and_time_math(self):
    plan = self._plan()
    # Horizontal travel 0.4 m at height 0.3; four vertical moves of 0.2 m.
    self.assertAlmostEqual(plan.total_distance_m, 0.4 + 4 * 0.2)
    expected_time = 0.4 / 1.0 + 0.8 / 0.25 + 0.5 + 0.5
    self.assertAlmostEqual(plan.estimated_cycle_time_s, expected_time)

  def test_rejects_same_pick_and_place(self):
    with self.assertRaises(planner_core.PlannerError):
      self._plan(place=planner_core.Position(0.0, 0.0, 0.1))

  def test_rejects_non_positive_clearance(self):
    with self.assertRaises(planner_core.PlannerError):
      self._plan(clearance_m=0.0)

  def test_rejects_approach_faster_than_travel(self):
    with self.assertRaises(planner_core.PlannerError):
      self._plan(travel_speed_mps=0.5, approach_speed_mps=1.0)

  def test_rejects_non_finite_position(self):
    with self.assertRaises(planner_core.PlannerError):
      self._plan(pick=planner_core.Position(float("nan"), 0.0, 0.1))


if __name__ == "__main__":
  unittest.main()
