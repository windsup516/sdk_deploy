#pragma once
#include "basic_function.hpp"
#include "robot_interface.h"
#include "dds_command_interface.hpp"

namespace qw::components {
std::shared_ptr<interface::UserCommandInterface> MakeDdsCommand(types::RobotName name) {
    return std::make_shared<DdsCommandInterface>(name);
}

void AttachDdsNode(const std::shared_ptr<interface::UserCommandInterface>& command,
                   const std::shared_ptr<interface::RobotInterface>& robot) {
    auto dds = std::dynamic_pointer_cast<DdsCommandInterface>(command);
    if (dds) {
        dds->SetNode(robot->get_node());
    }
}
} // namespace qw::components
