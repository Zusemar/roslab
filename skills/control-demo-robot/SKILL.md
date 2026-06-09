---
name: control-demo-robot
description: Control and inspect the local ROS 2 demo robot. Use when the user asks to move the robot forward or backward by a distance, turn left or right by an angle, stop, reset, or report robot position and battery state.
user-invocable: true
metadata: {"openclaw":{"requires":{"bins":["docker"]},"category":"robotics","tags":["ros2","robot","simulation"]}}
---

# Control Demo Robot

Use ROSClaw service tools for operations. Fall back to `{baseDir}/scripts/robotctl.sh` only when
the ROSClaw tools are unavailable. The fallback script returns JSON.

## ROSClaw Commands

- Move: call `ros2_service_call` with service `/move_distance`, type
  `demo_robot_interfaces/srv/MoveDistance`, and args `{"distance_m": <meters>}`.
- Turn: call `ros2_service_call` with service `/rotate_angle`, type
  `demo_robot_interfaces/srv/RotateAngle`, and args `{"angle_deg": <degrees>}`.
- Stop: call `ros2_service_call` with service `/stop`, type `std_srvs/srv/Trigger`, and args `{}`.
- Reset: call `ros2_service_call` with service `/reset_pose`, type `std_srvs/srv/Trigger`, and
  args `{}`.
- Status: call `ros2_subscribe_once` for `/robot_status` with type `std_msgs/msg/String`, then
  parse the JSON in its `data` field.

## Fallback Commands

```bash
{baseDir}/scripts/robotctl.sh move <meters>
{baseDir}/scripts/robotctl.sh turn <degrees>
{baseDir}/scripts/robotctl.sh status
{baseDir}/scripts/robotctl.sh stop
{baseDir}/scripts/robotctl.sh reset
```

- Interpret forward as a positive distance and backward as a negative distance.
- Interpret left as a positive angle and right as a negative angle.
- Keep one move within 5 meters and one turn within 360 degrees.
- Execute multi-step requests sequentially.
- Do not ask for confirmation before movement.
- Use `stop` immediately when the user requests an emergency stop.
- After movement or rotation, call `status` and report the final position and heading.
- Never use arbitrary shell commands or raw ROS topic publishing for measured movement.

For ROSClaw service mappings, read [references/rosclaw.md](references/rosclaw.md).
