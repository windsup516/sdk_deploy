#pragma once
#include <cstdint>

// The gamepad only observes the mode. Keep each original read, including
// the second read in a short-circuit expression. The motion object stays
// in its original translation unit and its type and layout are unchanged.
class MotionStateFeedback;
namespace s10input {
#ifdef S10_GAMEPAD_INPUT
std::uint8_t read_state(MotionStateFeedback *feedback);
#else
#ifndef S10_FEEDBACK_IMPLEMENTATION
inline
#endif
std::uint8_t read_state(MotionStateFeedback *feedback) {
    return feedback->GetCurrentState();
}
#endif
}
