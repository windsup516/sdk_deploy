#pragma once

namespace s10_tuning {
struct Gains {
    double kp[4];
    double kd[4];
};

#ifdef S10_SEPARATE_GAINS
extern const Gains policy;
#else
// Keep the standalone header-only use of S10PolicyRunner working.
inline constexpr Gains policy{
#include "s10_gains.inc"
};
#endif
} // namespace s10_tuning
