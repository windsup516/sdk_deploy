#include "bound_subscription.hpp"
#include "drdds/msg/joints_data.hpp"
#include "drdds/msg/imu_data.hpp"

S10_NODE_FACTORY(drdds::msg::JointsData, DdsInterface);
S10_NODE_FACTORY(drdds::msg::ImuData, DdsInterface);
