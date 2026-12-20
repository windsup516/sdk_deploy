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
    controller = source("s10_compute", "main.cpp")
    input_unit = source("s10_compute", "unity_local_input_cxx.cxx")
    transport = source("s10_transport", "unity_0_cxx.cxx")
    contains(controller, "Eigen/Dense", "Eigen/Geometry", "onnxruntime_cxx_api.h",
             "s10_policy_runner.hpp", "rl_control_state.hpp", "keyboard_interface.hpp")
    contains(input_unit, "gamepad.cpp", "gamepad_interface.hpp", "udp_server.hpp",
             "json.hpp", "s10_control_parameters.cpp")
    contains(transport, "hardware.cpp", "dds_command.cpp", "dds_command_interface.hpp",
             "dds_interface.hpp", "s10_interface.hpp", "s10_endpoints.hpp")
    for dep in (transport, input_unit):
        contains(dep, "Eigen/Core")
        if "/Eigen/Dense" in dep:
            raise ValueError("Core-only input received an unintended Dense include")
    contains(source("s10_executor", "native_node.cpp"), "rclcpp/node.hpp",
             "rclcpp/subscription_base.hpp", "rclcpp/publisher_base.hpp")
    print("PASS component inputs: controller, gamepad, parameters, DDS, executor")

if __name__ == "__main__":
    check(Path(sys.argv[1]))
