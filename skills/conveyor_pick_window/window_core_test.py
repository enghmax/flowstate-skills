import unittest

from skills.conveyor_pick_window import window_core


class WindowCoreTest(unittest.TestCase):

  def _plan(self, **overrides):
    args = dict(
        belt_speed_mps=0.2,
        window_length_m=0.6,
        part_spacing_m=0.3,
        cycle_time_s=1.5,
        latency_s=0.3,
        safety_margin_s=0.2,
    )
    args.update(overrides)
    return window_core.plan_pick_window(**args)

  def test_window_time_and_feasibility(self):
    plan = self._plan()
    # 0.6 m at 0.2 m/s -> 3.0 s in window; latest start 3.0-1.5-0.2=1.3
    self.assertAlmostEqual(plan.window_time_s, 3.0)
    self.assertAlmostEqual(plan.latest_start_s, 1.3)
    self.assertAlmostEqual(plan.margin_s, 1.0)
    self.assertTrue(plan.feasible)

  def test_throughput_bounded_by_arrivals(self):
    plan = self._plan()
    # Arrival interval 0.3/0.2 = 1.5 s equals cycle -> 40/min.
    self.assertAlmostEqual(plan.max_picks_per_minute, 40.0)
    self.assertEqual(plan.parts_in_window, 3)

  def test_infeasible_when_belt_too_fast(self):
    plan = self._plan(belt_speed_mps=0.6)
    # Window time 1.0 s < cycle 1.5 s -> negative margin.
    self.assertFalse(plan.feasible)
    self.assertLess(plan.margin_s, 0)
    # Speed that exactly fits: 0.6 / (0.3+1.5+0.2) = 0.3 m/s.
    self.assertAlmostEqual(plan.required_belt_speed_mps, 0.3)

  def test_rejects_non_positive_belt_speed(self):
    with self.assertRaises(window_core.WindowError):
      self._plan(belt_speed_mps=0.0)

  def test_rejects_negative_latency(self):
    with self.assertRaises(window_core.WindowError):
      self._plan(latency_s=-0.1)

  def test_rejects_absurd_cycle_time(self):
    with self.assertRaises(window_core.WindowError):
      self._plan(cycle_time_s=60.0)


if __name__ == "__main__":
  unittest.main()
