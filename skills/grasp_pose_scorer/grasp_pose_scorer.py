#!/usr/bin/env python3
"""مهارة تسجيل أوضاع الإمساك (grasp-pose scorer skill) — غلاف Flowstate.

الغرض (Purpose):
    استلام أوضاع إمساك مرشحة من مهارة إدراك (perception)، رفض غير
    الصالح منها رفضًا صارمًا مع أسبابه، وتسجيل الناجين 0..100 حتى
    يجرّب تسلسل Flowstate أفضل إمساك أولًا ويتراجع بالترتيب عند الفشل.

لماذا غلاف رقيق (Why a thin wrapper):
    الرياضيات كلها في ``grasp_core.py`` الخالي من التبعيات والمختبَر
    ببايثون عادي (6 اختبارات)؛ هذا الملف يترجم الحدود فقط:
    proto ← نواة ← proto، ويحوّل ``GraspError`` إلى ``SkillError``.

سياق خلية العمل (Workcell context):
    المهارة الرابعة في مساحة عمل Hazem التجريبية، وقلب حالة الاستخدام
    المختارة: الالتقاط والوضع الموجَّه بالرؤية (vision-guided
    pick-and-place). عند توفّر Flowstate تقترن بمهارات إدراك وتخطيط
    حركة من الكتالوج؛ حتى ذلك الحين ترتيب حسابي لا تنفيذ إمساك.

تدفق التنفيذ (Execution flow):
    1) استلام الطلب وتسجيل المعاملات. 2) تحويل كل مرشح proto إلى
    ``GraspCandidate`` بفهم قائمة (list comprehension) يحفظ الترتيب
    والفهارس. 3) تفويض ``rank_grasp_poses``. 4) تحويل ``GraspError``
    إلى ``SkillError`` مع سلسلة السبب. 5) بناء النتيجة proto بفهم
    قائمة مماثل (الأسباب tuple ← list كما تتطلب الحقول المتكررة).

التبعيات (Dependencies): Intrinsic SDK، وحدات proto المولّدة بـ Bazel،
``absl.logging``، ونواة ``grasp_core``. التكامل (integration) غير
مختبَر محليًا (NOT TESTED) لاحتياجه بيئة SDK/Bazel.

حالة النشر (Publication status): محلية فقط — غير منشورة على GitHub،
وتنتظر قرار نشر من Hazem. لا يُدَّعى غير ذلك في أي مكان.
"""

from absl import logging

from intrinsic.skills.python import skill_interface
from intrinsic.util.decorators import overrides
from skills.grasp_pose_scorer import grasp_core
from skills.grasp_pose_scorer import grasp_pose_scorer_pb2 as grasp_proto


class GraspPoseScorer(skill_interface.Skill):
  """مهارة ترتيب أوضاع الإمساك الأفضل أولًا مع أسباب الرفض (ranks poses best-first).

  ترث واجهة مهارة Flowstate وتُستدعى عبر ``execute``؛ بلا حالة داخلية
  (stateless) فكل طلب مستقل، وإعادة المحاولة آمنة حسابيًا.
  """

  @overrides(skill_interface.Skill)
  def execute(
      self,
      request: skill_interface.ExecuteRequest[
          grasp_proto.GraspPoseScorerParams
      ],
      context: skill_interface.ExecuteContext,
  ) -> grasp_proto.GraspPoseScorerResult:
    """تنفيذ طلب ترتيب واحد: proto ← نواة ← proto (execute one ranking).

    المعاملات (Parameters):
        request: ``request.params`` من نوع ``GraspPoseScorerParams``:
            قائمة المرشحين (عرض/خلوص بالمتر، زاوية بالدرجات، ثقة
            0..1، مسافة بالمتر، قابلية وصول)، أقصى فتحة قابض (متر)،
            أدنى خلوص (متر)، أدنى ثقة، أقصى زاوية (درجات). التحقق
            التفصيلي من الحدود مسؤولية النواة.
        context: سياق تنفيذ Flowstate؛ غير مستخدم لأن الترتيب حساب
            خالص لا يمسّ موارد الخلية.

    الإرجاع (Returns): ``GraspPoseScorerResult``: كل الأوضاع مرتّبة
    (مقبولون الأفضل أولًا ثم مرفوضون بأسبابهم)، ``best_index``
    (‎-1‎ عند غياب مقبول)، و``accepted_count``.

    الاستثناءات (Raises): ``SkillError`` برسالة ``GraspError`` عند
    مدخلات فاسدة (قائمة فارغة/قيم خارج المجال)؛ «الكل مرفوض» نتيجة
    ناجحة لا خطأ.

    التعقيد (Complexity): زمن O(n log n) لعدد n مرشحًا (فرز النواة
    يهيمن؛ التحويلان O(n))، مساحة O(n).

    مثال (Example): مرشحان على قابض 0.08 م — ضعيف وقوي ← القوي
    ``best_index=1`` (تفاصيل الدرجات في ``grasp_core``).
    """
    # معاملات proto كما وصلت؛ التسجيل الكامل يسهّل تشخيص الرفض.
    params = request.params
    logging.info(f"Input params: {params}")

    # تحويل المرشحين إلى نوع النواة مع حفظ الترتيب: الفهارس في
    # النتيجة تشير لمواضع هذه القائمة نفسها، فأي إعادة ترتيب هنا
    # تكسر ربط النتيجة بمدخلات المستدعي.
    candidates = [
        grasp_core.GraspCandidate(
            grasp_width_m=c.grasp_width_m,
            clearance_m=c.clearance_m,
            approach_angle_deg=c.approach_angle_deg,
            vision_confidence=c.vision_confidence,
            distance_m=c.distance_m,
            reachable=c.reachable,
        )
        for c in params.candidates
    ]
    try:
      # تفويض كامل للنواة بمعاملات مسمّاة (لا اعتماد على الترتيب).
      ranking = grasp_core.rank_grasp_poses(
          candidates,
          gripper_max_width_m=params.gripper_max_width_m,
          min_clearance_m=params.min_clearance_m,
          min_confidence=params.min_confidence,
          max_angle_deg=params.max_angle_deg,
      )
    except grasp_core.GraspError as e:
      # رسالة النواة كما هي (تسمّي الحقل والفهرس) مع سلسلة السبب.
      raise skill_interface.SkillError(str(e)) from e

    # بناء نتيجة proto: أسباب الرفض tuple في النواة وlist في proto
    # (حقل متكرر repeated) — التحويل صريح حتى لا يفشل البناء.
    return grasp_proto.GraspPoseScorerResult(
        ranked=[
            grasp_proto.ScoredPose(
                index=s.index,
                score=s.score,
                accepted=s.accepted,
                rejection_reasons=list(s.reasons),
            )
            for s in ranking.ranked
        ],
        best_index=ranking.best_index,
        accepted_count=ranking.accepted_count,
    )
