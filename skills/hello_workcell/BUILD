load("@ai_intrinsic_sdks//bazel:skills.bzl", "py_skill", "skill_manifest")
load("@com_github_grpc_grpc//bazel:python_rules.bzl", "py_proto_library")
load("@com_google_protobuf//bazel:proto_library.bzl", "proto_library")
load("@rules_python//python:defs.bzl", "py_library", "py_test")

proto_library(
    name = "hello_workcell_proto",
    srcs = ["hello_workcell.proto"],
)

py_proto_library(
    name = "hello_workcell_py_pb2",
    deps = [":hello_workcell_proto"],
)

skill_manifest(
    name = "hello_workcell_manifest",
    src = "hello_workcell_manifest.textproto",
    deps = [":hello_workcell_proto"],
)

py_library(
    name = "hello_workcell",
    srcs = ["hello_workcell.py"],
    deps = [
        ":hello_workcell_py_pb2",
        "@ai_intrinsic_sdks//intrinsic/skills/python:skill_interface",
        "@ai_intrinsic_sdks//intrinsic/util:decorators",
        "@com_google_absl_py//absl/logging",
        "@com_google_protobuf//:protobuf_python",
    ],
)

py_skill(
    name = "hello_workcell_skill",
    manifest = ":hello_workcell_manifest",
    deps = [
        "hello_workcell_py_pb2",
        ":hello_workcell",
    ],
)

py_test(
    name = "hello_workcell_test",
    size = "small",
    srcs = ["hello_workcell_test.py"],
    main = "hello_workcell_test.py",
    deps = [
        ":hello_workcell",
        "@ai_intrinsic_sdks//intrinsic/skills/testing:skill_test_utils",
    ],
)
