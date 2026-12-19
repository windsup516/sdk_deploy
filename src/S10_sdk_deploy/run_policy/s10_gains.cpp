#include "s10_gains.hpp"

#ifdef S10_SEPARATE_GAINS
namespace s10_tuning {
const Gains policy{
#include "s10_gains.inc"
};
} // namespace s10_tuning
#endif
