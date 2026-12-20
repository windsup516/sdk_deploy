// Offline inference only. No ROS node, network connection or hardware commands.
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include "s10_policy_runner.hpp"

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    const bool edited = std::string(argv[2]) == "edit";
    if (!edited && std::string(argv[2]) != "full") return 2;
    std::ofstream trace(argv[3], std::ios::binary);
    if (!trace) return 3;
    S10PolicyRunner policy("S10", argv[1]);
    policy.OnEnter();
    types::RobotBasicState sensor;
    types::UserCommand cmd{};
    for (int tick = 0; tick < 224; ++tick) {
        sensor.base_omega[2] = 0.01f * (tick % 11 - 5);
        sensor.joint_pos[0] = 0.01f * (tick % 7 - 3);
        cmd.forward_vel_scale = tick < 158 ? 0.f : .05f;
        cmd.side_vel_scale = tick >= 180 && tick < 200 ? .05f : 0.f;
        cmd.turnning_vel_scale = tick >= 200 ? .05f : 0.f;
        auto action = policy.getRobotAction(sensor, cmd);
        const auto mat = action.ConvertToMat();
        if (mat.rows() != 16 || mat.cols() != 5 || !mat.allFinite()) return 4;
        for (int i = 0; i < 16; ++i) {
            const auto j = i % 4;
            const float kp = j == 3 ? 0.f : (edited && j == 0 ? 81.f : 80.f);
            const float kd = j == 3 ? .8f : (edited && j == 0 ? 2.25f : 2.f);
            const float ramp = tick < 150 ? float(.2 + .8 * (tick / 150.f)) : 1.f;
            const float damp = tick < 150 ? 1.5f : 1.f;
            if (std::abs(action.kp[i]-kp*ramp) > 2.e-5f ||
                std::abs(action.kd[i]-kd*damp) > 1.e-5f) {
                std::fprintf(stderr, "Gain mismatch at tick %d joint %d: kp=%g kd=%g\n",
                             tick, i, action.kp[i], action.kd[i]);
                return 5;
            }
        }
        trace.write(reinterpret_cast<const char*>(mat.data()), mat.size()*sizeof(float));
    }
    trace.close();
    if (!trace) return 6;
    std::printf("224 inference calls, all 16 joints checked, steady hip kp=%g kd=%g\n",
                edited ? 81. : 80., edited ? 2.25 : 2.);
}
