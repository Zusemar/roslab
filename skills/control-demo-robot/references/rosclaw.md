# ROSClaw Mapping

ROSClaw connects to the demo through `ws://localhost:9090`.

Prefer the skill's `robotctl.sh` commands for deterministic measured movement. When explicitly
using ROSClaw tools, use these services:

| Intent | ROSClaw tool | Service | Type | Args |
|---|---|---|---|---|
| Move | `ros2_service_call` | `/move_distance` | `demo_robot_interfaces/srv/MoveDistance` | `{"distance_m": 1.0}` |
| Turn | `ros2_service_call` | `/rotate_angle` | `demo_robot_interfaces/srv/RotateAngle` | `{"angle_deg": 90.0}` |
| Stop | `ros2_service_call` | `/stop` | `std_srvs/srv/Trigger` | `{}` |
| Reset | `ros2_service_call` | `/reset_pose` | `std_srvs/srv/Trigger` | `{}` |
| Status | `ros2_subscribe_once` | `/robot_status` | `std_msgs/msg/String` | none |

Positive distance moves forward. Positive angle turns left.

