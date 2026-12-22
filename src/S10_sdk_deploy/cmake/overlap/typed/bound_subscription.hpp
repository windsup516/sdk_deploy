#pragma once

// Explicit instantiation of the existing Node member template, not a
// specialization. There is no additional call in the runtime path.
#include <functional>
#include <memory>
#include <string>
#include <utility>
#include "rclcpp/rclcpp.hpp"

class DdsInterface;
class DdsCommandInterface;

namespace s10_build {
// Match std::bind(&Owner::Handler, this, std::placeholders::_1). The SDK
// takes the shared pointer by value. Top-level const is not part of the
// function type. No callback object or instance is constructed here.
template<class Message, class Owner>
using Bound = decltype(std::bind(
    std::declval<void (Owner::*)(typename Message::SharedPtr)>(),
    std::declval<Owner *>(), std::placeholders::_1));
}  // namespace s10_build

// Emit either an explicit instantiation declaration or its corresponding
// definition. Write out the argument types to pin the actual Jazzy overload.
#define S10_NODE_FACTORY(Message, Owner)                                    \
    template std::shared_ptr<rclcpp::Subscription<Message>>                  \
    rclcpp::Node::create_subscription<Message, s10_build::Bound<Message, Owner>>( \
        const std::string &, const rclcpp::QoS &,                            \
        s10_build::Bound<Message, Owner> &&,                                 \
        const rclcpp::SubscriptionOptionsWithAllocator<std::allocator<void>> &, \
        typename rclcpp::Subscription<Message>::MessageMemoryStrategyType::SharedPtr)
