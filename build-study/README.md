# S10 SDK build measurements

Work in progress for [Deep Robotics open challenge 2](https://developer.deeprobotics.cn/community/t/337).
Based on the unmodified upstream revision aebe93a7db39ecfec01af40ba269b8456b733d94.
Implementation and measurements assisted by OpenAI Codex.

The benchmark compares the same colcon command on two clean trees, then edits the first kp and kd of each leg and rebuilds each without cleaning. It operates on disposable copies only. Timing is measured through process exit, including installation. The public CI runner is native arm64, not an S10. Runtime behavior, hardware timings and prize eligibility remain unverified.
