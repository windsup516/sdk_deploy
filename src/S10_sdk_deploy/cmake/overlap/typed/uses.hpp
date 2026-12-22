#pragma once

#include "bound_subscription.hpp"
#include "drdds/msg/joints_data.hpp"
#include "drdds/msg/imu_data.hpp"
#include "drdds/msg/battery_data.hpp"
#include "drdds/msg/steer.hpp"
#include "std_msgs/msg/string.hpp"

extern S10_NODE_FACTORY(drdds::msg::JointsData, DdsInterface);
extern S10_NODE_FACTORY(drdds::msg::ImuData, DdsInterface);
extern S10_NODE_FACTORY(drdds::msg::BatteryData, DdsInterface);
extern S10_NODE_FACTORY(drdds::msg::Steer, DdsCommandInterface);
extern S10_NODE_FACTORY(std_msgs::msg::String, DdsCommandInterface);

#undef S10_NODE_FACTORY
