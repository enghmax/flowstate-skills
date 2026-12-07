#!/usr/bin/env python3
"""اختبارات وحدة لنواة تسجيل أوضاع الإمساك (unit tests for grasp_core).

الغرض: إثبات أن الترتيب والرفض الصارم بأسبابه وكسر التعادل وحدود
الدرجة ورفض المدخلات الفاسدة كلها تعمل كما هو موثق، ببايثون عادي
دون SDK (6 اختبارات) — الدليل القابل للتشغيل محليًا على النواة.

استراتيجية الاختبار (Test strategy):
    مصنع أوضاع (``pose``) يبني مرشحًا «قويًا» افتراضيًا عند ذروة
    ملاءمة العرض (0.056 م على قابض 0.08 م = 70%)، وكل اختبار يغيّر
    عاملًا واحدًا ليعزل أثره: مقارنة قوي/ضعيف، خمسة أسباب رفض دفعة
    واحدة، ذروة العرض، كسر التعادل، حدود الدرجة، والمدخلات الفاسدة.

التشغيل (Run): من جذر المستودع:
    PYTHONPATH=. python3 -m unittest skills.grasp_pose_scorer.grasp_core_test -v
"""

import unittest

from skills.grasp_pose_scorer import grasp_core
from skills.grasp_pose_scorer.grasp_core import GraspCandidate, GraspError


def pose(**kw):
  """مصنع مرشح اختبار (test pose factory): وضع قوي افتراضي قابل للتعديل.

  الغرض: خط أساس واحد معروف الجودة (عرض عند ذروة 70% على قابض
  0.08 م، خلوص 0.03 م، زاوية 5°، ثقة 0.9، مسافة 0.4 م، قابل
  للوصول)؛ كل اختبار يبدّل عاملًا واحدًا فيتضح أثره منفردًا.

  المعاملات (Parameters): kw — تجاوزات لأي حقل من حقول المرشح.
  الإرجاع (Returns): ``GraspCandidate`` جاهز للترتيب.
  التعقيد (Complexity): زمن O(1)، مساحة O(1).
  """
  base = dict(grasp_width_m=0.056, clearance_m=0.03, approach_angle_deg=5.0,
              vision_confidence=0.9, distance_m=0.4, reachable=True)
  base.update(kw)
  return GraspCandidate(**base)


class RankGraspPosesTest(unittest.TestCase):
  """مجموعة اختبارات الترتيب: فوز الأقوى، الرفض بأسبابه، الذروة، التعادل، الحدود، الفساد.

  كل اختبار مستقل يبني مرشحيه عبر ``pose``؛ لا حالة مشتركة.
  """

  def test_best_pose_wins(self):
    """يثبت: الوضع الأقوى إجمالًا يفوز ويتصدر الترتيب رغم تأخره في الإدخال.

    لماذا يهم: هذا هو الغرض الأساسي للنواة — ترتيب محاولة يبدأ
    بالأنجح. الضعيف متدهور في ثلاثة عوامل معًا (ثقة/زاوية/مسافة)
    فيثبت أن الدمج الموزون لا عامل منفرد يقود القرار.
    """
    weak = pose(vision_confidence=0.55, approach_angle_deg=40.0, distance_m=1.2)
    strong = pose()
    ranking = grasp_core.rank_grasp_poses([weak, strong], 0.08)
    self.assertEqual(ranking.best_index, 1)
    self.assertEqual(ranking.accepted_count, 2)
    self.assertGreater(ranking.ranked[0].score, ranking.ranked[1].score)

  def test_hard_rejections_carry_reasons(self):
    """يثبت: كل سبب رفض صارم من الخمسة يُنتج اسمه الصحيح، ولا مقبول إطلاقًا.

    لماذا يهم: أسباب الرفض هي سجل التشخيص الذي يعتمد عليه التسلسل
    والمشغّل؛ سبب خاطئ أو مفقود يضلّل الإصلاح. و``best_index=-1``
    يثبت إشارة «لا تحاول» الصريحة عند غياب أي مقبول.
    """
    ranking = grasp_core.rank_grasp_poses(
        [pose(reachable=False), pose(grasp_width_m=0.09),
         pose(clearance_m=0.002), pose(vision_confidence=0.3),
         pose(approach_angle_deg=60.0)], 0.08)
    self.assertEqual(ranking.best_index, -1)
    self.assertEqual(ranking.accepted_count, 0)
    reasons = [s.reasons[0] for s in ranking.ranked]
    self.assertEqual(reasons, ["unreachable", "wider_than_gripper",
                               "insufficient_clearance",
                               "low_vision_confidence",
                               "approach_angle_too_steep"])

  def test_width_fit_prefers_mid_utilization(self):
    """يثبت: ملاءمة العرض تفضّل استخدام ~70% من فتحة القابض على الضيق جدًا.

    لماذا يهم: منحنى الذروة (لا «الأضيق أفضل») قرار تصميمي مقصود —
    قبضة ضيقة جدًا ضعيفة؛ الاختبار يحمي المنحنى من أن يُبسَّط سهوًا
    إلى علاقة رتيبة في تعديل مستقبلي.
    """
    # 0.056 m on a 0.08 m gripper is the 70% sweet spot.
    sweet = pose(grasp_width_m=0.056)
    narrow = pose(grasp_width_m=0.012)
    ranking = grasp_core.rank_grasp_poses([narrow, sweet], 0.08)
    self.assertEqual(ranking.best_index, 1)

  def test_tie_breaks_toward_earlier_candidate(self):
    """يثبت: عند تساوي الدرجتين يفوز المرشح الأسبق في قائمة الإدخال.

    لماذا يهم: كسر تعادل حتمي (deterministic) يجعل السلوك قابلًا
    للتنبؤ والتكرار، ويحفظ معنى ترتيب الإدراك الأصلي بدل ترتيب
    يعتمد على تفاصيل الفرز الداخلية.
    """
    ranking = grasp_core.rank_grasp_poses([pose(), pose()], 0.08)
    self.assertEqual(ranking.best_index, 0)
    self.assertEqual(ranking.ranked[0].score, ranking.ranked[1].score)

  def test_score_bounds(self):
    """يثبت: درجة المقبول موجبة ولا تتجاوز 100.

    لماذا يهم: حدود الدرجة عقد مع المستهلك (عتبات قبول/عرض)؛ درجة
    خارج 0..100 تكسر أي عتبة مبنية عليها. مرشح وحيد يختبر أيضًا
    حالة الدفعة ذات العنصر الواحد (تطبيع مسافة حدّي).
    """
    ranking = grasp_core.rank_grasp_poses([pose()], 0.08)
    self.assertGreater(ranking.ranked[0].score, 0.0)
    self.assertLessEqual(ranking.ranked[0].score, 100.0)

  def test_invalid_inputs_raise(self):
    """يثبت: أربع صور لمدخلات فاسدة ترفع ``GraspError`` (لا رفضًا صامتًا).

    لماذا يهم: التمييز بين «مدخل فاسد» (استثناء) و«وضع سيئ» (رفض
    بأسباب) جوهر العقد؛ قائمة فارغة وقابض صفري وثقة فوق 1 وNaN
    تغطي أربع قواعد تحقق مختلفة (وجود/مجال معامل/مجال حقل/انتهاء).
    """
    with self.assertRaises(GraspError):
      grasp_core.rank_grasp_poses([], 0.08)
    with self.assertRaises(GraspError):
      grasp_core.rank_grasp_poses([pose()], 0.0)
    with self.assertRaises(GraspError):
      grasp_core.rank_grasp_poses([pose(vision_confidence=1.5)], 0.08)
    with self.assertRaises(GraspError):
      grasp_core.rank_grasp_poses([pose(grasp_width_m=float("nan"))], 0.08)


if __name__ == "__main__":
  unittest.main()
