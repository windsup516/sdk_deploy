#pragma once

// Default-node ROS 2 Jazzy endpoints for the optional S10 workspace build.
// The five subscriptions use different generated C++ types, but share the
// executor adapter. Keep node and executor definitions in one .cpp file.
#include <functional>
#include <memory>
#include <string>
#include <utility>
#include <rosidl_runtime_cpp/message_type_support_decl.hpp>
#ifndef S10_SPLIT_COMPONENTS
#include <rclcpp/time.hpp>
#include <rclcpp/utilities.hpp>
#endif

namespace rclcpp {
class Node;
class SubscriptionBase;
class PublisherBase;
}

namespace s10wire {
using Node = std::shared_ptr<rclcpp::Node>;
using Input = std::shared_ptr<rclcpp::SubscriptionBase>;
using Output = std::shared_ptr<rclcpp::PublisherBase>;
using Message = std::shared_ptr<void>;
using Allocate = Message (*)();
using CopyLoan = Message (*)(const void *);
using Deliver = std::function<void(Message)>;
using Support = const rosidl_message_type_support_t &;

Node make_node(const char * name);
void spin(const Node & node);
void spin_some(const Node & node);
Input make_input(const Node &, const char *, Support, Allocate, CopyLoan, Deliver);
Output make_output(const Node &, const char *, Support);
void send(const Output &, const void *);

template<class T, class Handler>
Input subscribe(const Node & node, const char * topic, Handler handler) {
    auto & type = *rosidl_typesupport_cpp::get_message_type_support_handle<T>();
    return make_input(node, topic, type,
        []() -> Message { return std::make_shared<T>(); },
        [](const void * data) -> Message { return std::make_shared<T>(*static_cast<const T *>(data)); },
        [fn = std::move(handler)](Message data) {
            fn(std::static_pointer_cast<T>(std::move(data)));
        });
}

template<class T>
class Publisher {
    Output target_;
public:
    Publisher(const Node & node, const char * topic)
        : target_(make_output(node, topic,
              *rosidl_typesupport_cpp::get_message_type_support_handle<T>())) {}
    void publish(const T & value) const { send(target_, &value); }
};
} // namespace s10wire
