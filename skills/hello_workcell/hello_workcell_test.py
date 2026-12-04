import unittest

from intrinsic.skills.python import skill_interface
from intrinsic.skills.testing import skill_test_utils as stu
from skills.hello_workcell import hello_workcell
from skills.hello_workcell import hello_workcell_pb2 as hello_proto


class HelloWorkcellTest(unittest.TestCase):

  def test_execute_ready(self):
    skill = hello_workcell.HelloWorkcell()
    context = stu.make_test_execute_context(resource_handles={})
    params = hello_proto.HelloWorkcellParams(
        operator_name="Hazem", warmup_cycles=3
    )
    request = stu.make_test_execute_request(params)
    result = skill.execute(request, context)
    self.assertTrue(result.ready)
    self.assertEqual(result.cycles_completed, 3)
    self.assertIn("Hazem", result.greeting)

  def test_execute_rejects_negative_cycles(self):
    skill = hello_workcell.HelloWorkcell()
    context = stu.make_test_execute_context(resource_handles={})
    params = hello_proto.HelloWorkcellParams(
        operator_name="Hazem", warmup_cycles=-1
    )
    request = stu.make_test_execute_request(params)
    with self.assertRaises(skill_interface.SkillError):
      skill.execute(request, context)


if __name__ == "__main__":
  unittest.main()
