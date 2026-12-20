#pragma once
#include <climits>
#ifndef S10_GAMEPAD_INPUT
#include "basic_function.hpp"
#endif
#include "user_command_interface.h"
using namespace interface;
#include "udp_server.hpp"

namespace qw::components {
std::shared_ptr<interface::UserCommandInterface> MakeGamepad(
    types::RobotName name, std::shared_ptr<UdpServer>& server) {
    auto gamepad = std::make_shared<GamepadInterface>(name);
    server = std::make_shared<UdpServer>(gamepad.get());
    return gamepad;
}
} // namespace qw::components
