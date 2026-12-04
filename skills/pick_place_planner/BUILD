load("@ai_intrinsic_sdks//bazel:skills.bzl", "py_skill", "skill_manifest")
load("@com_github_grpc_grpc//bazel:python_rules.bzl", "py_proto_library")
load("@com_google_protobuf//bazel:proto_library.bzl", "proto_library")
load("@rules_python//python:defs.bzl", "py_library", "py_test")

proto_library(
    name = "pick_place_planner_proto",
    srcs = ["pick_place_planner.proto"],
)

py_proto_library(
    name = "pick_place_planner_py_pb2",
    deps = [":pick_place_planner_proto"],
)

skill_manifest(
    name = "pick_place_planner_manifest",
    src = "pick_place_planner_manifest.textproto",
    deps = [":pick_place_planner_proto"],
)

py_library(
    name = "planner_core",
    srcs = ["planner_core.py"],
)

py_library(
    name = "pick_place_planner",
    srcs = ["pick_place_planner.py"],
    deps = [
        ":pick_place_planner_py_pb2",
        ":planner_core",
        "@ai_intrinsic_sdks//intrinsic/skills/python:skill_interface",
        "@ai_intrinsic_sdks//intrinsic/util:decorators",
        "@com_google_absl_py//absl/logging",
        "@com_google_protobuf//:protobuf_python",
    ],
)

py_skill(
    name = "pick_place_planner_skill",
    manifest = ":pick_place_planner_manifest",
    deps = [
        "pick_place_planner_py_pb2",
        ":pick_place_planner",
    ],
)

py_test(
    name = "planner_core_test",
    size = "small",
    srcs = ["planner_core_test.py"],
    main = "planner_core_test.py",
    deps = [
        ":planner_core",
    ],
)
