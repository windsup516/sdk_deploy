#pragma once
#include "basic_function.hpp"
#include "robot_interface.h"
using namespace interface;
#include "hardware/s10_interface.hpp"

namespace qw::components {
std::shared_ptr<interface::RobotInterface> MakeRobot() {
    return std::make_shared<S10Interface>("S10");
}
} // namespace qw::components
