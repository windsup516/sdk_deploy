#pragma once

#include <climits>
#include <memory>
#include "custom_types.h"

class UdpServer;
namespace interface {
class UserCommandInterface;
class RobotInterface;
}

#ifdef S10_SPLIT_COMPONENTS
#define S10_FACTORY_LINKAGE
#else
#define S10_FACTORY_LINKAGE inline
#endif

namespace qw::components {
S10_FACTORY_LINKAGE std::shared_ptr<interface::RobotInterface> MakeRobot();
S10_FACTORY_LINKAGE std::shared_ptr<interface::UserCommandInterface> MakeGamepad(
    types::RobotName name, std::shared_ptr<UdpServer>& server);
S10_FACTORY_LINKAGE std::shared_ptr<interface::UserCommandInterface> MakeDdsCommand(types::RobotName name);
S10_FACTORY_LINKAGE void AttachDdsNode(const std::shared_ptr<interface::UserCommandInterface>& command,
                   const std::shared_ptr<interface::RobotInterface>& robot);
} // namespace qw::components

// A consumer including the state machine without the SDK build still gets
// the concrete classes and inline definitions in the same translation unit.
#ifndef S10_SPLIT_COMPONENTS
#include "components/hardware.ipp"
#include "components/gamepad.ipp"
#include "components/dds_command.ipp"
#endif
#undef S10_FACTORY_LINKAGE
