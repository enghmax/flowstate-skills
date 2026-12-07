# تعريف بناء Bazel لمهارة تسجيل أوضاع الإمساك (Bazel build definition).
#
# الغرض: وصف أهداف البناء وتبعياتها بنمط المستودع نفسه: نواة
# تسجيل (grasp_core) بلا تبعيات SDK تُختبر مستقلة، وغلاف يربط
# SDK ووحدات proto المولّدة، وهدف مهارة قابل للنشر مع البيان.
#
# حالة النشر: المهارة محلية فقط، غير منشورة على GitHub بعد، وتنتظر
# قرار نشر من Hazem؛ وجود هدف py_skill هنا يعني جاهزية بناء لا نشرًا.
#
# ملاحظة بيئة: Bazel غير متوفر في بيئة التوثيق الحالية؛ التحقق
# المحلي ببايثون عادي (unittest + py_compile). التعليقات لا تغيّر
# أي قاعدة بناء.

# قواعد مهارات Intrinsic: تغليف مهارة بايثون وبيانها لـ Flowstate.
load("@ai_intrinsic_sdks//bazel:skills.bzl", "py_skill", "skill_manifest")
# توليد وحدات proto لبايثون: ينتج grasp_pose_scorer_pb2.
load("@com_github_grpc_grpc//bazel:python_rules.bzl", "py_proto_library")
# تعريف مكتبة proto الخام: مصدر توليد الكود.
load("@com_google_protobuf//bazel:proto_library.bzl", "proto_library")
# قواعد بايثون القياسية (py_library/py_test).
load("@rules_python//python:defs.bzl", "py_library", "py_test")

# هدف proto الخام: عقد رسائل الترتيب كمصدر وحيد للحقيقة.
proto_library(
    name = "grasp_pose_scorer_proto",
    srcs = ["grasp_pose_scorer.proto"],
)

# هدف وحدات proto لبايثون: الكود المولّد الذي يستورده الغلاف.
py_proto_library(
    name = "grasp_pose_scorer_py_pb2",
    deps = [":grasp_pose_scorer_proto"],
)

# هدف بيان المهارة: تحقق من textproto مقابل رسالة العقد.
skill_manifest(
    name = "grasp_pose_scorer_manifest",
    src = "grasp_pose_scorer_manifest.textproto",
    deps = [":grasp_pose_scorer_proto"],
)

# مكتبة نواة التسجيل: بلا deps — رفض صارم ودرجات موزونة خالصة
# قابلة للاختبار ببايثون عادي.
py_library(
    name = "grasp_core",
    srcs = ["grasp_core.py"],
)

# مكتبة الغلاف: نواة + proto مولّدة + واجهة SDK + overrides +
# تسجيل absl + protobuf؛ تبعيات SDK محصورة في هذا الهدف.
py_library(
    name = "grasp_pose_scorer",
    srcs = ["grasp_pose_scorer.py"],
    deps = [
        ":grasp_pose_scorer_py_pb2",
        ":grasp_core",
        "@ai_intrinsic_sdks//intrinsic/skills/python:skill_interface",
        "@ai_intrinsic_sdks//intrinsic/util:decorators",
        "@com_google_absl_py//absl/logging",
        "@com_google_protobuf//:protobuf_python",
    ],
)

# هدف المهارة القابلة للنشر (py_skill): تنفيذ + بيان + proto في
# حزمة؛ يُبنى داخل مساحة عمل SDK ولا يعني نشرًا خارجيًا بحد ذاته.
py_skill(
    name = "grasp_pose_scorer_skill",
    manifest = ":grasp_pose_scorer_manifest",
    deps = [
        "grasp_pose_scorer_py_pb2",
        ":grasp_pose_scorer",
    ],
)

# هدف اختبار النواة: grasp_core فقط — يعمل ببايثون عادي أيضًا.
py_test(
    name = "grasp_core_test",
    size = "small",
    srcs = ["grasp_core_test.py"],
    main = "grasp_core_test.py",
    deps = [
        ":grasp_core",
    ],
)
