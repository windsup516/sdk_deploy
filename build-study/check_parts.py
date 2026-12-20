"""Verify the compiler read the expected source groups in the measured S10 tree."""
from pathlib import Path
import sys

def check(stage):
    def source(group, leaf):
        files = list((stage / "CMakeFiles" / (group + ".dir")).rglob(leaf + ".o.d"))
        if len(files) != 1:
            raise ValueError(f"Expected one {leaf} dependency file in {group}, got {files}")
        return files[0].read_text().replace("\\\n", " ")
    def contains(s, *headers):
        for name in headers:
            if "/" + name not in s:
                raise ValueError(f"Missing compiler dependency {name}")
    controller = source("s10_compute", "unity_controller_cxx.cxx")
    input_unit = source("s10_compute", "gamepad.cpp")
    transport = source("s10_transport", "unity_0_cxx.cxx")
    contains(controller, "main.cpp", "s10_control_parameters.cpp", "feedback.cpp",
             "motion_state_feedback.hpp", "s10_feedback.hpp", "Eigen/Core",
             "Eigen/LU", "Eigen/Geometry", "onnxruntime_cxx_api.h",
             "s10_policy_runner.hpp", "rl_control_state.hpp", "keyboard_interface.hpp")
    contains(input_unit, "gamepad.cpp", "gamepad_interface.hpp", "udp_server.hpp",
             "json.hpp", "s10_feedback.hpp", "user_command_interface.h")
    contains(transport, "hardware.cpp", "dds_command.cpp", "dds_command_interface.hpp",
             "dds_interface.hpp", "s10_interface.hpp", "s10_endpoints.hpp")
    contains(transport, "Eigen/Core")
    if "/Eigen/" in input_unit or "/motion_state_feedback.hpp" in input_unit:
        raise ValueError("Gamepad input unexpectedly included the controller math")
    if "/Eigen/Dense" in transport or "/Eigen/Dense" in controller:
        raise ValueError("Unexpected Dense umbrella in the measured workspace")
    contains(source("s10_executor", "native_node.cpp"), "rclcpp/node.hpp",
             "rclcpp/subscription_base.hpp", "rclcpp/publisher_base.hpp")
    print("PASS component inputs: controller, gamepad, parameters, DDS, executor")

if __name__ == "__main__":
    check(Path(sys.argv[1]))
