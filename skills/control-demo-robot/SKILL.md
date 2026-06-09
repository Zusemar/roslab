---
name: control-demo-robot
description: Control and inspect the local ROS 2 demo robot. Use when the user asks to move the robot forward or backward by a distance, turn left or right by an angle, stop, reset, or report robot position and battery state.
user-invocable: true
metadata: {"openclaw":{"requires":{"bins":["docker"]},"category":"robotics","tags":["ros2","robot","simulation"]}}
---

# Control Demo Robot

Use only `{baseDir}/scripts/robotctl.sh` for robot operations. It is the project's own adapter:
it enters the robot container and runs the custom ROS 2 client. The script returns JSON.

## Commands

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
