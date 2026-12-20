#pragma once
#include <functional>
#include <memory>
#include "rclcpp/node.hpp"

// Keep the application's existing typed subscription members. Only the
// template construction machinery moves to per-message compilation units.
namespace s10_topics {
template<class Message>
std::shared_ptr<rclcpp::Subscription<Message>> listen(
    const std::shared_ptr<rclcpp::Node>& node, const char *topic,
    std::function<void(std::shared_ptr<Message>)> callback);
} // namespace s10_topics
