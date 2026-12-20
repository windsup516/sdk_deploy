// Compare gamepad input with the same motion feedback object in every mode.
// All events are passed directly to the handler. No sockets or robot needed.
#include <climits>
#include <cstring>
#include <stdexcept>

#ifndef INPUT_TEST_DRIVER
#include "common_types.h"
using namespace types;
#include "user_command_interface.h"
using namespace interface;
#include "gamepad_interface.hpp"

void exercise_input(MotionStateFeedback &feedback, void (*set_mode)(MotionStateFeedback &, int)) {
    GamepadInterface pad(RobotName::S10);
    pad.SetMotionStateFeedback(&feedback);
    UserCommand * const control = pad.GetUserCommand();
    const auto apply = [&](unsigned kind, const std::string &items) {
        const std::string sample = "{\"PatrolDevice\":{\"Type\":" + std::to_string(kind)
            + ",\"Command\":" + std::to_string(kCmdSteer) + ",\"Items\":" + items + "}}";
        DataInfo input{};
        input.ip = "fixture";
        input.buffer = sample.data();
        input.len = static_cast<ssize_t>(sample.size());
        std::string response;
        if (!pad.ParseData(input, response)) throw std::runtime_error("Input rejected");
        // Successful axis updates are intentionally silent in the SDK.
        if (kind == ((CA9TypeHigh << 16) | MotionTypeLow)) {
            if (!response.empty()) throw std::runtime_error("Unexpected steering response");
            return;
        }
        const auto reply = json::parse(response).at("PatrolDevice");
        if (reply.at("Type") != kind || reply.at("Command") != kCmdSteer ||
            reply.at("Items").at("ErrorCode") != 0)
            throw std::runtime_error("Unexpected status");
    };
    const int states[] = {WaitingForStand, StandingUp, JointDamping, LieDown, RLControlMode};
    const unsigned key_type = (CA9TypeHigh << 16) | SDKTypeLow;
    const unsigned steer_type = (CA9TypeHigh << 16) | MotionTypeLow;
    unsigned cases = 0;
    for (int state : states) {
        set_mode(feedback, state);
        for (char key : std::string("CABD")) {
            control->target_mode = static_cast<uint8_t>(state);
            int expected = state;
            if (key == 'C' && (state == WaitingForStand || state == LieDown)) expected = StandingUp;
            if (key == 'A' && state == StandingUp) expected = RLControlMode;
            if (key == 'B' && (state == StandingUp || state == RLControlMode)) expected = LieDown;
            if (key == 'D') expected = JointDamping;
            apply(key_type, std::string("{\"KeyList\":[\"G12_KEY_") + key + "\"]}");
            if (control->target_mode != expected) throw std::runtime_error("Mode mismatch");
            std::cout << "mode " << state << " " << key << " " << expected << "\n";
            ++cases;
        }
    }
    apply(steer_type, R"({"X":0.125,"Y":-0.25,"Yaw":0.5})");
    if (control->forward_vel_scale != .125f || control->side_vel_scale != -.25f ||
        control->turnning_vel_scale != .5f) throw std::runtime_error("Steering mismatch");
    apply(steer_type, R"({"X":0,"Y":0})");
    if (control->forward_vel_scale != 0 || control->side_vel_scale != 0 ||
        control->turnning_vel_scale != .5f) throw std::runtime_error("Optional yaw mismatch");
    if (cases != 20) throw std::runtime_error("Incomplete inputs");
    std::cout << "PASS gamepad 20 mode decisions and 2 axis updates\n";
}
#else
#include "common_types.h"
using namespace types;
#include "motion_state_feedback.hpp"
void exercise_input(MotionStateFeedback &, void (*)(MotionStateFeedback &, int));
int main() {
    MotionStateFeedback feedback;
    exercise_input(feedback, [](MotionStateFeedback &value, int mode) { value.UpdateCurrentState(mode); });
}
#endif
