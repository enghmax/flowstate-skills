#!/usr/bin/env python3
"""نواة تسجيل أوضاع الإمساك (grasp-pose scoring core) — منطق خالص.

الغرض (Purpose):
    مهارة إدراك (perception) تقترح عدة أوضاع إمساك مرشحة (candidate
    grasp poses) لقطعة واحدة؛ هذه النواة تجيب: أي وضع يُجرَّب أولًا،
    وبأي ترتيب تُجرَّب البدائل إذا فشل إمساك؟ تُرفض الأوضاع غير
    الصالحة رفضًا صارمًا (hard rejection) مع الاحتفاظ بأسباب الرفض،
    وتُسجَّل الأوضاع الناجية من 0 إلى 100 بأوزان مفسَّرة.

لماذا نواة منفصلة بلا تبعيات (Why dependency-free):
    لا استيراد لـ Intrinsic SDK؛ الرياضيات تُختبر ببايثون عادي قبل
    توفّر Flowstate. الغلاف في ``grasp_pose_scorer.py`` يربط النتائج
    بأنواع proto ويحوّل ``GraspError`` إلى ``SkillError``.

سياق خلية العمل (Workcell context):
    في الالتقاط الموجَّه بالرؤية (vision-guided pick-and-place) نادرًا
    ما يوجد وضع إمساك وحيد؛ الإدراك يقترح بدائل متفاوتة الجودة.
    الترتيب الجيد يعني: محاولة أولى أنجح غالبًا، وبدائل مرتبة عند
    الفشل، وسجل أسباب يفسّر لماذا تخطّى التسلسل وضعًا معينًا. النموذج
    حسابي (درجات وأوزان توضيحية) لا يضمن نجاح إمساك فيزيائي ولا
    يغني عن تخطيط حركة فعلي (motion planning) وفحص تصادم (collision).

تدفق التنفيذ (Execution flow):
    1) ``_validate``: تحقق شامل من المعاملات وكل مرشح.
    2) لكل مرشح: ``_rejection_reasons`` تجمع كل أسباب الرفض الصارم
       (لا تتوقف عند أول سبب — السجل الكامل أبلغ للتشخيص).
    3) الناجون يُسجَّلون بـ``_score`` (خمسة مكونات موزونة 0..1).
    4) الترتيب: مقبولون تنازلي الدرجة، والتعادل للأسبق في القائمة
       (ترتيب الإدراك يبقى ذا معنى)، ثم المرفوضون بترتيب الإدخال.

التبعيات (Dependencies): ``math`` و``dataclasses`` فقط (مكتبة قياسية).

حالة النشر (Publication status): هذه المهارة محلية فقط حتى الآن —
غير منشورة على GitHub، وتنتظر قرار نشر من Hazem. لا يُدَّعى غير ذلك.
"""

import math
from dataclasses import dataclass, field

# سقف عقلانية للعروض (maximum width) بالمتر: عرض إمساك أو فتحة قابض
# فوق متر واحد خارج نطاق قابضات خلايا الالتقاط النموذجية؛ الرفض
# يصدّ أخطاء الوحدات (سم بدل م) قبل أن تلوث الدرجات.
MAX_WIDTH_M = 1.0
# سقف عقلانية للخلوص (maximum clearance) بالمتر: خلوص أصابع فوق متر
# غير معقول فيزيائيًا لهذا النموذج ويشير غالبًا لخطأ إدخال.
MAX_CLEARANCE_M = 1.0
# سقف عقلانية لمسافة السفر (maximum distance) بالمتر: مسافة فوق 10 م
# لوضع إمساك واحد تعني غالبًا إطار إحداثيات خاطئًا أو خطأ وحدات.
MAX_DISTANCE_M = 10.0
# أقصى انحراف زاوية اقتراب (maximum approach angle) بالدرجات: فوق
# 90° يصبح «الاقتراب» من الجانب المعاكس؛ حدّ هندسي صارم لا تفضيلي.
MAX_ANGLE_DEG = 90.0

# أوزان المكونات (component weights)؛ مجموعها 1.0 حتمًا حتى تقع
# الدرجة في 0..100. التوزيع: ملاءمة العرض الأثقل (0.25) لأن قبضة
# بعرض خاطئ تفشل فيزيائيًا مهما حسُنت بقية العوامل؛ الخلوص والزاوية
# والثقة متساوية (0.20) كعوامل نجاح أولية؛ المسافة الأخف (0.15)
# لأنها كلفة زمن لا شرط نجاح. تغيير أي وزن يعيد ترتيب البدائل
# المتقاربة — عدّله بوعي ووثّق السبب، لا ضبطًا عشوائيًا.
WEIGHTS = {
    "width_fit": 0.25,
    "clearance": 0.20,
    "angle": 0.20,
    "confidence": 0.20,
    "distance": 0.15,
}


class GraspError(ValueError):
  """خطأ تحقق في معاملات تسجيل الإمساك (invalid grasp-scoring parameters).

  الغرض: توحيد فشل التحقق في استثناء واحد يحوّله الغلاف إلى
  ``SkillError``. التمييز الجوهري: المدخلات الفاسدة (قيم خارج
  المجال/NaN/قائمة فارغة) استثناء، أما وضع مرشح سيئ الجودة فليس
  خطأ — يُرفض مع أسبابه داخل النتيجة، لأن «كل الأوضاع مرفوضة» جواب
  تصميمي مشروع يجب أن يصل للمستدعي.

  يُرفَع عندما: لا مرشحين، أو أي معامل/حقل مرشح غير منتهٍ أو خارج
  مجاله الموثق في ``_validate``.
  """


@dataclass(frozen=True)
class GraspCandidate:
  """وضع إمساك مرشح واحد (one candidate grasp pose) كما اقترحه الإدراك.

  مجمّد (frozen): المرشح «مشاهدة» لا تُحرَّر أثناء التسجيل؛ أي تصحيح
  يأتي كقائمة جديدة من الإدراك.

  الحقول (Fields):
      grasp_width_m: عرض القطعة بين الإصبعين عند هذا الوضع بالمتر؛ (0, 1.0].
      clearance_m: الخلوص الحر حول الأصابع عند هذا الوضع بالمتر؛ [0, 1.0].
      approach_angle_deg: انحراف اتجاه الاقتراب عن الاتجاه المثالي
          بالدرجات؛ [0, 90] وصفر هو المثالي.
      vision_confidence: ثقة الإدراك في هذا الوضع؛ [0, 1] بلا وحدة.
      distance_m: مسافة سفر الروبوت للوصول لهذا الوضع بالمتر؛ [0, 10].
      reachable: ``False`` عندما استبعد تخطيط الحركة هذا الوضع
          مسبقًا (حكم خارجي يُحترم كرفض صارم لا كدرجة منخفضة).
  """
  grasp_width_m: float       # Object width between the fingers at this pose.
  clearance_m: float         # Free space around the fingers at this pose.
  approach_angle_deg: float  # Deviation from the ideal approach; 0 is ideal.
  vision_confidence: float   # Perception confidence for this pose, 0..1.
  distance_m: float          # Robot travel distance to reach this pose.
  reachable: bool = True     # False when motion planning already ruled it out.


@dataclass(frozen=True)
class ScoredPose:
  """نتيجة تقييم مرشح واحد (scoring outcome for one candidate) — مجمّدة.

  الحقول (Fields):
      index: موضع المرشح في قائمة المستدعي (يربط النتيجة بمدخلها).
      score: الدرجة الموزونة 0..100؛ صفر للمرفوضين دائمًا حتى لا
          يتسلل مرفوض إلى الترتيب برقم مرتفع.
      accepted: ``True`` إذا اجتاز كل القيود الصارمة.
      reasons: أسباب الرفض (tuple of str) بترتيب فحص ثابت؛ فارغة
          للمقبولين. الاحتفاظ بكل الأسباب لا أولها فقط يختصر دورات
          التشخيص (وضع قد يكون واسعًا وقليل الخلوص معًا).
  """
  index: int                 # Index into the caller's candidate list.
  score: float               # 0..100; 0 for rejected poses.
  accepted: bool
  reasons: tuple = field(default_factory=tuple)  # Rejection reasons, if any.


@dataclass(frozen=True)
class GraspRanking:
  """الترتيب النهائي (final ranking) الجاهز للتنفيذ التسلسلي — مجمّد.

  الحقول (Fields):
      ranked: كل الأوضاع: المقبولون الأفضل أولًا ثم المرفوضون
          بترتيب الإدخال (المرفوضون في الذيل للسجل لا للتنفيذ).
      best_index: فهرس أفضل مقبول في قائمة المستدعي، أو ‎-1‎ عندما
          لا مقبول إطلاقًا (إشارة صريحة «لا تحاول» للتسلسل).
      accepted_count: عدد من اجتازوا كل القيود الصارمة.
  """
  ranked: tuple              # ScoredPose, best accepted first, then rejected.
  best_index: int            # Index of the best accepted pose, or -1.
  accepted_count: int


def _check_finite(name, value):
  """فرض انتهاء قيمة عددية (finiteness guard) برسالة تسمّي الحقل.

  الغرض: NaN/inf يفسدان المقارنات والدرجات بصمت (مقارنات NaN دائمًا
  False)؛ فحص مبكر واحد يمنع درجة NaN تتسلل إلى الترتيب.

  المعاملات (Parameters): name — اسم الحقل للرسالة؛ value — القيمة.
  الإرجاع (Returns): ``None`` عند النجاح.
  الاستثناءات (Raises): ``GraspError`` عند قيمة غير منتهية.
  التعقيد (Complexity): زمن O(1)، مساحة O(1).
  """
  if not math.isfinite(value):
    raise GraspError(f"{name} must be finite, got {value}")


def _validate(candidates, gripper_max_width_m, min_clearance_m,
              min_confidence, max_angle_deg):
  """التحقق الشامل من المعاملات وكل مرشح قبل أي تسجيل (validate-all-first).

  الغرض: فصل «مدخل فاسد» (استثناء) عن «وضع سيئ» (رفض موثق بالأسباب)؛
  بلا هذا الفصل قد يخفي رفضٌ وضعٍ خطأَ إدخالٍ في المعاملات نفسها.

  المعاملات (Parameters):
      candidates: قائمة ``GraspCandidate`` غير فارغة.
      gripper_max_width_m: أقصى فتحة قابض بالمتر؛ (0, 1.0].
      min_clearance_m: أدنى خلوص أصابع مطلوب بالمتر؛ [0, 1.0].
      min_confidence: أدنى ثقة إدراك مقبولة؛ [0, 1].
      max_angle_deg: أقصى انحراف زاوية مقبول بالدرجات؛ (0, 90].

  الإرجاع (Returns): ``None`` عند النجاح الكامل.
  الاستثناءات (Raises): ``GraspError`` عند أول مخالفة، برسالة تسمّي
  الحقل وفهرس المرشح (``candidates[i].field``) لتحديد موضع الخطأ فورًا.

  التعقيد (Complexity): زمن O(n) لعدد n مرشحًا (فحص ثابت لكل مرشح)،
  مساحة O(1).
  """
  # قائمة فارغة تعني أن الإدراك لم يقترح شيئًا: خطأ استدعاء لا نتيجة
  # «لا مقبول» — التمييز يمنع تسلسلًا من تفسير صمت الإدراك كرفض.
  if not candidates:
    raise GraspError("at least one grasp candidate is required")
  _check_finite("gripper_max_width_m", gripper_max_width_m)
  if gripper_max_width_m <= 0 or gripper_max_width_m > MAX_WIDTH_M:
    raise GraspError(
        f"gripper_max_width_m must be in (0, {MAX_WIDTH_M}], "
        f"got {gripper_max_width_m}")
  _check_finite("min_clearance_m", min_clearance_m)
  if min_clearance_m < 0 or min_clearance_m > MAX_CLEARANCE_M:
    raise GraspError(
        f"min_clearance_m must be in [0, {MAX_CLEARANCE_M}], "
        f"got {min_clearance_m}")
  _check_finite("min_confidence", min_confidence)
  if not 0.0 <= min_confidence <= 1.0:
    raise GraspError(f"min_confidence must be in [0, 1], got {min_confidence}")
  _check_finite("max_angle_deg", max_angle_deg)
  if max_angle_deg <= 0 or max_angle_deg > MAX_ANGLE_DEG:
    raise GraspError(
        f"max_angle_deg must be in (0, {MAX_ANGLE_DEG}], got {max_angle_deg}")
  # فحص كل مرشح على حدة: الانتهاء أولًا لكل الحقول، ثم المجالات —
  # رسالة بفهرس المرشح تجعل إصلاح مصدر الإدراك مباشرًا.
  for i, c in enumerate(candidates):
    for name in ("grasp_width_m", "clearance_m", "approach_angle_deg",
                 "vision_confidence", "distance_m"):
      _check_finite(f"candidates[{i}].{name}", getattr(c, name))
    if c.grasp_width_m <= 0 or c.grasp_width_m > MAX_WIDTH_M:
      raise GraspError(f"candidates[{i}].grasp_width_m out of range")
    if c.clearance_m < 0 or c.clearance_m > MAX_CLEARANCE_M:
      raise GraspError(f"candidates[{i}].clearance_m out of range")
    if c.approach_angle_deg < 0 or c.approach_angle_deg > MAX_ANGLE_DEG:
      raise GraspError(f"candidates[{i}].approach_angle_deg out of range")
    if not 0.0 <= c.vision_confidence <= 1.0:
      raise GraspError(f"candidates[{i}].vision_confidence out of range")
    if c.distance_m < 0 or c.distance_m > MAX_DISTANCE_M:
      raise GraspError(f"candidates[{i}].distance_m out of range")


def _rejection_reasons(c, gripper_max_width_m, min_clearance_m,
                       min_confidence, max_angle_deg):
  """جمع كل أسباب الرفض الصارم لمرشح واحد (collect all hard-rejection reasons).

  الغرض: القيود الصارمة (hard constraints) بوابة عبور/منع لا تفضيل:
  وضع غير قابل للوصول أو أعرض من القابض لن ينجح مهما ارتفعت درجته،
  فلا معنى لتسجيله أصلًا. جمع كل الأسباب (لا أولها) يعطي سجل تشخيص
  كاملًا بمرور واحد.

  المعاملات (Parameters):
      c: المرشح (``GraspCandidate``) بعد اجتياز ``_validate``.
      gripper_max_width_m: أقصى فتحة قابض بالمتر.
      min_clearance_m: أدنى خلوص مطلوب بالمتر.
      min_confidence: أدنى ثقة إدراك مقبولة [0, 1].
      max_angle_deg: أقصى انحراف زاوية مقبول بالدرجات.

  الإرجاع (Returns): قائمة أسباب (list of str) بترتيب فحص ثابت:
  unreachable، wider_than_gripper، insufficient_clearance،
  low_vision_confidence، approach_angle_too_steep — فارغة = مقبول.
  الترتيب الثابت يجعل السجلات والاختبارات قابلة للمقارنة.

  التعقيد (Complexity): زمن O(1)، مساحة O(1) (خمسة فحوص كحد أقصى).
  """
  reasons = []
  # حكم تخطيط الحركة الخارجي يُحترم أولًا: وضع مستبعد حركيًا لا يُنقذه
  # أي تفوق في بقية العوامل.
  if not c.reachable:
    reasons.append("unreachable")
  # أعرض من فتحة القابض: استحالة فيزيائية للإغلاق حول القطعة.
  if c.grasp_width_m > gripper_max_width_m:
    reasons.append("wider_than_gripper")
  # خلوص دون الحد الأدنى: خطر اصطدام الأصابع بالعوائق المجاورة.
  if c.clearance_m < min_clearance_m:
    reasons.append("insufficient_clearance")
  # ثقة إدراك دون الحد: الوضع نفسه مشكوك في وجوده/موضعه.
  if c.vision_confidence < min_confidence:
    reasons.append("low_vision_confidence")
  # زاوية اقتراب شديدة الانحراف: إمساك مائل يرفع خطر الانزلاق.
  if c.approach_angle_deg > max_angle_deg:
    reasons.append("approach_angle_too_steep")
  return reasons


def _score(c, gripper_max_width_m, min_clearance_m, max_angle_deg,
           max_distance_m):
  """حساب الدرجة الموزونة 0..100 لمرشح مقبول (weighted score for a survivor).

  الغرض: تحويل خمسة عوامل غير متجانسة الوحدات إلى مكونات معيارية
  0..1 ثم دمجها بالأوزان — مقارنة عادلة قابلة للتفسير مكونًا مكونًا.

  المعاملات (Parameters):
      c: مرشح مقبول (اجتاز الرفض الصارم).
      gripper_max_width_m: أقصى فتحة قابض بالمتر (مرجع ملاءمة العرض).
      min_clearance_m: أدنى خلوص مطلوب بالمتر (مرجع تشبّع الخلوص).
      max_angle_deg: أقصى زاوية مقبولة بالدرجات (مرجع مكون الزاوية).
      max_distance_m: أبعد مسافة بين كل المرشحين بالمتر (مرجع تطبيع
          المسافة النسبي داخل هذه الدفعة).

  الإرجاع (Returns): ``float`` في 0..100 (100 = مثالي في كل مكون).

  المكونات (Components) — كلها 0..1 والأعلى أفضل:
      width_fit: ذروته عند استخدام ~70% من فتحة القابض؛ أضيق من ذلك
          قبضة ضعيفة، وأوسع خطر اصطدام أصابع — منحنى مثلثي حول 0.7.
      clearance: يتشبع عند 3× الحد الأدنى المطلوب (خلوص إضافي بعد
          ذلك لا يضيف أمانًا يستحق مكافأة)؛ 1.0 إذا كان الحد صفرًا.
      angle: خطي من 1 عند 0° إلى 0 عند الحد الأقصى.
      confidence: ثقة الإدراك كما هي (معيارية أصلًا).
      distance: نسبي داخل الدفعة: الأقرب 1 والأبعد 0؛ 1.0 إذا تساوت
          كل المسافات عند صفر. نسبيّته تعني أن الدرجات تُقارن داخل
          الدفعة الواحدة لا عبر دفعات مختلفة.

  التعقيد (Complexity): زمن O(1)، مساحة O(1).

  مثال عددي (Worked example): مرشح بعرض 0.056 م على قابض 0.08 م ←
  استخدام 0.7 ← width_fit=1.0 (الذروة)؛ خلوص 0.03 مع حد أدنى 0.01
  ← min(1, 0.03/0.03)=1.0؛ زاوية 5° من حد 45° ← 0.889؛ ثقة 0.9؛
  مسافة 0.4 من أبعد 0.4 ← 0.0؛ الدرجة = 100×(0.25+0.20+0.178+0.18+0)
  ≈ 80.8.
  """
  # Width fit peaks when the grasp uses ~70% of the gripper opening:
  # too narrow risks a weak grip, too wide risks finger collision.
  # نسبة الاستخدام (utilization) بلا وحدة: عرض الإمساك ÷ فتحة القابض.
  utilization = c.grasp_width_m / gripper_max_width_m
  # منحنى مثلثي حول 0.7: يهبط خطيًا إلى صفر عند استخدام 0 أو 1.4
  # (الأخير مستحيل للمقبولين لأن العرض <= الفتحة أصلًا)، ويُقصّ عند
  # صفر احترازيًا حتى لا تظهر درجة سالبة.
  width_fit = max(0.0, 1.0 - abs(utilization - 0.7) / 0.7)
  # Clearance saturates at 3x the required minimum.
  # تشبّع الخلوص عند ثلاثة أضعاف الحد الأدنى: ما فوق ذلك أمان زائد
  # لا يستحق أن يزاحم عوامل النجاح الأخرى في الدرجة.
  clearance = min(1.0, c.clearance_m / (3.0 * min_clearance_m)) \
      if min_clearance_m > 0 else 1.0
  # مكون الزاوية خطي: كل درجة انحراف إضافية تكلّف النسبة نفسها.
  angle = 1.0 - (c.approach_angle_deg / max_angle_deg)
  # مكون المسافة نسبي داخل الدفعة (تطبيع بالأبعد)؛ كل المسافات صفر
  # تعني لا تمييز ممكنًا فتُمنح العلامة الكاملة للجميع بعدالة.
  distance = 1.0 - (c.distance_m / max_distance_m) if max_distance_m > 0 else 1.0
  parts = {
      "width_fit": width_fit,
      "clearance": clearance,
      "angle": angle,
      "confidence": c.vision_confidence,
      "distance": distance,
  }
  # الدمج الموزون ×100: مجموع الأوزان 1.0 يبقي الناتج في 0..100.
  return 100.0 * sum(WEIGHTS[k] * v for k, v in parts.items())


def rank_grasp_poses(candidates, gripper_max_width_m, min_clearance_m=0.01,
                     min_confidence=0.5, max_angle_deg=45.0):
  """ترتيب المرشحين الأفضل أولًا مع أسباب رفض المرفوضين (rank best-first).

  الغرض: الدالة العامة الوحيدة في النواة؛ تعطي التسلسل (sequence)
  ترتيب محاولة جاهزًا: جرّب ``best_index`` أولًا، ثم التالي في
  ``ranked`` عند الفشل، وتوقّف عند المرفوضين (درجتهم صفر).

  المعاملات (Parameters):
      candidates: تسلسل ``GraspCandidate`` (يُحوَّل لقائمة داخليًا حتى
          تُقبل أي iterable)؛ غير فارغ.
      gripper_max_width_m: أقصى فتحة قابض بالمتر؛ (0, 1.0].
      min_clearance_m: أدنى خلوص أصابع بالمتر؛ [0, 1.0]، افتراضي 0.01
          (1 سم — حد ابتدائي معقول يُضبط بحسب القابض والقطع).
      min_confidence: أدنى ثقة إدراك؛ [0, 1]، افتراضي 0.5 (أقل من
          النصف تخمين أكثر منه إدراكًا).
      max_angle_deg: أقصى انحراف زاوية بالدرجات؛ (0, 90]، افتراضي
          45.0 (نصف الطريق للحد الهندسي — تحفظ ابتدائي).

  الإرجاع (Returns): ``GraspRanking``: مقبولون تنازلي الدرجة ثم
  مرفوضون بترتيب الإدخال؛ ``best_index=-1`` عند غياب أي مقبول.

  الاستثناءات (Raises): ``GraspError`` من ``_validate`` عند مدخلات
  فاسدة فقط؛ «الكل مرفوض» نتيجة مشروعة لا استثناء.

  الخوارزمية (Algorithm): تحقق O(n)، ثم لكل مرشح رفضٌ أو تسجيل، ثم
  فرز المقبولين بمفتاح (-score, index): التنازلي بالدرجة، والتعادل
  للأسبق إدخالًا حتى يبقى ترتيب الإدراك الأصلي مؤثرًا عند التساوي.

  التعقيد (Complexity): زمن O(n log n) (الفرز يهيمن)، مساحة O(n).

  مثال (Example): مرشحان على قابض 0.08 م — ضعيف (ثقة 0.55، زاوية
  40°، مسافة 1.2 م) وقوي (ثقة 0.9، زاوية 5°، مسافة 0.4 م) ← القوي
  أولًا و``best_index=1`` (مثبت في الاختبارات).
  """
  # تحويل لأي iterable إلى قائمة: نحتاج فهارس ثابتة ومرورًا متكررًا.
  candidates = list(candidates)
  _validate(candidates, gripper_max_width_m, min_clearance_m,
            min_confidence, max_angle_deg)
  # أبعد مسافة في الدفعة مرجع تطبيع مكون المسافة النسبي.
  max_distance_m = max(c.distance_m for c in candidates)
  scored = []
  for i, c in enumerate(candidates):
    reasons = _rejection_reasons(c, gripper_max_width_m, min_clearance_m,
                                 min_confidence, max_angle_deg)
    if reasons:
      # المرفوض درجته صفر دائمًا: لا يتسلل للترتيب برقم، وأسبابه
      # كاملة في النتيجة لسجل التشخيص.
      scored.append(ScoredPose(i, 0.0, False, tuple(reasons)))
    else:
      scored.append(ScoredPose(
          i, _score(c, gripper_max_width_m, min_clearance_m, max_angle_deg,
                    max_distance_m), True))
  # فرز المقبولين: درجة تنازلية، والتعادل للأسبق (ترتيب الإدراك يبقى
  # كاسر تعادل ذا معنى بدل ترتيب عشوائي).
  accepted = sorted((s for s in scored if s.accepted),
                    key=lambda s: (-s.score, s.index))
  # المرفوضون بترتيب الإدخال الأصلي في ذيل النتيجة للسجل.
  rejected = [s for s in scored if not s.accepted]
  return GraspRanking(
      ranked=tuple(accepted + rejected),
      best_index=accepted[0].index if accepted else -1,
      accepted_count=len(accepted),
  )
