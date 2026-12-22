#include "bound_subscription.hpp"
#include "drdds/msg/battery_data.hpp"
#include "drdds/msg/steer.hpp"

S10_NODE_FACTORY(drdds::msg::BatteryData, DdsInterface);
S10_NODE_FACTORY(drdds::msg::Steer, DdsCommandInterface);
