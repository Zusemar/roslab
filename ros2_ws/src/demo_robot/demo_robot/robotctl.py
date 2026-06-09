import argparse
import json
import sys

import rclpy
from demo_robot_interfaces.srv import MoveDistance, RotateAngle
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger


class RobotClient(Node):
    def __init__(self) -> None:
        super().__init__("robotctl")

    def call(self, service_type, name: str, request, timeout: float = 30.0):
        client = self.create_client(service_type, name)
        if not client.wait_for_service(timeout_sec=3.0):
            raise RuntimeError(f"service {name} is unavailable")
        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout)
        if not future.done() or future.result() is None:
            raise RuntimeError(f"service {name} timed out")
        return future.result()

    def status(self) -> dict:
        result: dict | None = None

        def receive(msg: String) -> None:
            nonlocal result
            result = json.loads(msg.data)

        subscription = self.create_subscription(String, "/robot_status", receive, 10)
        end = self.get_clock().now().nanoseconds + 3_000_000_000
        while result is None and self.get_clock().now().nanoseconds < end:
            rclpy.spin_once(self, timeout_sec=0.1)
        self.destroy_subscription(subscription)
        if result is None:
            raise RuntimeError("status topic timed out")
        return result


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="robotctl")
    commands = result.add_subparsers(dest="command", required=True)

    move = commands.add_parser("move", help="move forward or backward by meters")
    move.add_argument("distance", type=float)

    turn = commands.add_parser("turn", help="turn left (+) or right (-) by degrees")
    turn.add_argument("angle", type=float)

    commands.add_parser("status", help="print current state")
    commands.add_parser("stop", help="stop immediately")
    commands.add_parser("reset", help="reset pose and battery")
    return result


def main(args=None) -> None:
    parsed = parser().parse_args(args)
    rclpy.init()
    node = RobotClient()
    output: dict
    exit_code = 0
    try:
        if parsed.command == "move":
            response = node.call(
                MoveDistance,
                "/move_distance",
                MoveDistance.Request(distance_m=parsed.distance),
                timeout=25.0,
            )
            output = {"success": response.success, "message": response.message}
        elif parsed.command == "turn":
            response = node.call(
                RotateAngle,
                "/rotate_angle",
                RotateAngle.Request(angle_deg=parsed.angle),
                timeout=20.0,
            )
            output = {"success": response.success, "message": response.message}
        elif parsed.command == "stop":
            response = node.call(Trigger, "/stop", Trigger.Request())
            output = {"success": response.success, "message": response.message}
        elif parsed.command == "reset":
            response = node.call(Trigger, "/reset_pose", Trigger.Request())
            output = {"success": response.success, "message": response.message}
        else:
            output = {"success": True, "status": node.status()}
        if not output.get("success", False):
            exit_code = 1
    except Exception as exc:
        output = {"success": False, "error": str(exc)}
        exit_code = 1
    finally:
        node.destroy_node()
        rclpy.shutdown()

    print(json.dumps(output, ensure_ascii=False, separators=(",", ":")))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

