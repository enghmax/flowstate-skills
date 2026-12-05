load("@ai_intrinsic_sdks//bazel:skills.bzl", "py_skill", "skill_manifest")
load("@com_github_grpc_grpc//bazel:python_rules.bzl", "py_proto_library")
load("@com_google_protobuf//bazel:proto_library.bzl", "proto_library")
load("@rules_python//python:defs.bzl", "py_library", "py_test")

proto_library(
    name = "conveyor_pick_window_proto",
    srcs = ["conveyor_pick_window.proto"],
)

py_proto_library(
    name = "conveyor_pick_window_py_pb2",
    deps = [":conveyor_pick_window_proto"],
)

skill_manifest(
    name = "conveyor_pick_window_manifest",
    src = "conveyor_pick_window_manifest.textproto",
    deps = [":conveyor_pick_window_proto"],
)

py_library(
    name = "window_core",
    srcs = ["window_core.py"],
)

py_library(
    name = "conveyor_pick_window",
    srcs = ["conveyor_pick_window.py"],
    deps = [
        ":conveyor_pick_window_py_pb2",
        ":window_core",
        "@ai_intrinsic_sdks//intrinsic/skills/python:skill_interface",
        "@ai_intrinsic_sdks//intrinsic/util:decorators",
        "@com_google_absl_py//absl/logging",
        "@com_google_protobuf//:protobuf_python",
    ],
)

py_skill(
    name = "conveyor_pick_window_skill",
    manifest = ":conveyor_pick_window_manifest",
    deps = [
        "conveyor_pick_window_py_pb2",
        ":conveyor_pick_window",
    ],
)

py_test(
    name = "window_core_test",
    size = "small",
    srcs = ["window_core_test.py"],
    main = "window_core_test.py",
    deps = [
        ":window_core",
    ],
)
