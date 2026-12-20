#include "s10_endpoints.hpp"
#include <rclcpp/executors.hpp>
#include <rclcpp/node.hpp>
#include <rclcpp/node_interfaces/node_topics_interface.hpp>
#include <rclcpp/publisher_base.hpp>
#include <rclcpp/subscription_base.hpp>
#include <rclcpp/serialized_message.hpp>
#include <rclcpp/exceptions.hpp>
#include <rcl/error_handling.h>
#include <stdexcept>

namespace s10wire {
namespace {
using Base = rclcpp::node_interfaces::NodeBaseInterface;
using Buffer = std::shared_ptr<rclcpp::SerializedMessage>;
using Info = const rclcpp::MessageInfo &;
namespace dynamic = rclcpp::dynamic_typesupport;

// S10 constructs a default node. Unlike a generic serialized subscription,
// the normal executor path takes directly into the generated message object.
rcl_subscription_options_t input_options() {
    auto options = rcl_subscription_get_default_options();
    options.qos = rclcpp::QoS(10).get_rmw_qos_profile();
    return options;
}

rcl_publisher_options_t output_options() {
    auto options = rcl_publisher_get_default_options();
    options.qos = rclcpp::QoS(10).get_rmw_qos_profile();
    return options;
}

class Receiver final : public rclcpp::SubscriptionBase {
    Allocate allocate_;
    CopyLoan copy_;
    Deliver deliver_;
    [[noreturn]] static void wrong_kind() {
        throw std::logic_error("this endpoint takes only generated ROS messages");
    }
public:
    Receiver(Base * base, const char * name, Support type,
             Allocate allocate, CopyLoan copy, Deliver deliver)
      : SubscriptionBase(base, type, name, input_options(), {}, true),
        allocate_(allocate), copy_(copy), deliver_(std::move(deliver)) {}

    Message create_message() override { return allocate_(); }
    void return_message(Message & value) override { value.reset(); }
    void handle_message(Message & value, Info) override { deliver_(value); }
    void handle_loaned_message(void * data, Info) override {
        // The executor owns the original loan and returns it after dispatch.
        // Give a handler that retains a shared pointer its own storage.
        deliver_(copy_(data));
    }

    // These paths cannot be selected for the ROS_MESSAGE delivery kind.
    Buffer create_serialized_message() override { return std::make_shared<rclcpp::SerializedMessage>(); }
    void return_serialized_message(Buffer & value) override { value.reset(); }
    void handle_serialized_message(const Buffer &, Info) override { wrong_kind(); }
    dynamic::DynamicMessageType::SharedPtr get_shared_dynamic_message_type() override { wrong_kind(); }
    dynamic::DynamicMessage::SharedPtr get_shared_dynamic_message() override { wrong_kind(); }
    dynamic::DynamicSerializationSupport::SharedPtr get_shared_dynamic_serialization_support() override {
        wrong_kind();
    }
    dynamic::DynamicMessage::SharedPtr create_dynamic_message() override { wrong_kind(); }
    void return_dynamic_message(dynamic::DynamicMessage::SharedPtr &) override { wrong_kind(); }
    void handle_dynamic_message(const dynamic::DynamicMessage::SharedPtr &, Info) override { wrong_kind(); }
};

class Sender final : public rclcpp::PublisherBase {
public:
    Sender(Base * base, const char * name, Support type)
      : PublisherBase(base, name, type, output_options(), {}, true) {}
};

Base * checked_base(const Node & node) {
    auto * base = node->get_node_base_interface().get();
    if (base->get_use_intra_process_default()) {
        throw std::invalid_argument("Use the standalone typed build for intra-process communication");
    }
    return base;
}
} // namespace

Node make_node(const char * name) { return std::make_shared<rclcpp::Node>(name); }
void spin(const Node & node) { rclcpp::spin(node); }
void spin_some(const Node & node) { rclcpp::spin_some(node); }

Input make_input(const Node & node, const char * name, Support type,
                 Allocate allocate, CopyLoan copy, Deliver deliver) {
    auto input = std::make_shared<Receiver>(checked_base(node), name, type,
                                            allocate, copy, std::move(deliver));
    node->get_node_topics_interface()->add_subscription(input, nullptr);
    return input;
}

Output make_output(const Node & node, const char * name, Support type) {
    auto output = std::make_shared<Sender>(checked_base(node), name, type);
    node->get_node_topics_interface()->add_publisher(output, nullptr);
    return output;
}

void send(const Output & output, const void * data) {
    auto publisher = output->get_publisher_handle();
    const auto rc = rcl_publish(publisher.get(), data, nullptr);
    if (rc == RCL_RET_OK) return;
    if (rc == RCL_RET_PUBLISHER_INVALID &&
        rcl_publisher_is_valid_except_context(publisher.get()) &&
        !rcl_context_is_valid(rcl_publisher_get_context(publisher.get()))) {
        rcl_reset_error();
        return;
    }
    rclcpp::exceptions::throw_from_rcl_error(rc, "S10 joint command publish failed");
}
} // namespace s10wire
