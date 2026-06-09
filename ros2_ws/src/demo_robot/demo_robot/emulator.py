import json
import math
import threading
import time
from dataclasses import dataclass, field

import rclpy
from demo_robot_interfaces.srv import MoveDistance, RotateAngle
from geometry_msgs.msg import Pose2D, TransformStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import BatteryState, JointState
from std_msgs.msg import String
from std_srvs.srv import Trigger
from tf2_ros import TransformBroadcaster

from demo_robot.kinematics import clamp, integrate_pose


@dataclass
class MotionGoal:
    kind: str
    amount: float
    progress: float = 0.0
    completed: threading.Event = field(default_factory=threading.Event)
    success: bool = False
    message: str = ""


class DemoRobot(Node):
    UPDATE_HZ = 30.0
    LINEAR_SPEED = 0.35
    ANGULAR_SPEED = math.radians(60.0)
    MAX_DISTANCE = 5.0
    MAX_ANGLE_DEG = 360.0
    CMD_VEL_TIMEOUT = 1.0

    def __init__(self) -> None:
        super().__init__("demo_robot")
        self._lock = threading.RLock()
        self._callback_group = ReentrantCallbackGroup()
        self._goal: MotionGoal | None = None
        self._x = 0.0
        self._y = 0.0
        self._yaw = 0.0
        self._linear_velocity = 0.0
        self._angular_velocity = 0.0
        self._last_cmd_vel = 0.0
        self._battery = 100.0
        self._wheel_rotation = 0.0
        self._last_tick = time.monotonic()

        self._odom_pub = self.create_publisher(Odometry, "/odom", 10)
        self._pose_pub = self.create_publisher(Pose2D, "/robot_pose", 10)
        self._battery_pub = self.create_publisher(BatteryState, "/battery_state", 10)
        self._joint_pub = self.create_publisher(JointState, "/joint_states", 10)
        self._status_pub = self.create_publisher(String, "/robot_status", 10)
        self._tf = TransformBroadcaster(self)

        self.create_subscription(
            Twist,
            "/cmd_vel",
            self._on_cmd_vel,
            10,
            callback_group=self._callback_group,
        )
        self.create_service(
            MoveDistance,
            "/move_distance",
            self._move_distance,
            callback_group=self._callback_group,
        )
        self.create_service(
            RotateAngle,
            "/rotate_angle",
            self._rotate_angle,
            callback_group=self._callback_group,
        )
        self.create_service(
            Trigger,
            "/stop",
            self._stop,
            callback_group=self._callback_group,
        )
        self.create_service(
            Trigger,
            "/reset_pose",
            self._reset_pose,
            callback_group=self._callback_group,
        )
        self.create_timer(
            1.0 / self.UPDATE_HZ,
            self._tick,
            callback_group=self._callback_group,
        )
        self.get_logger().info("Demo robot is ready")

    def _on_cmd_vel(self, msg: Twist) -> None:
        with self._lock:
            if self._goal is not None:
                return
            self._linear_velocity = clamp(msg.linear.x, -0.75, 0.75)
            self._angular_velocity = clamp(msg.angular.z, -2.0, 2.0)
            self._last_cmd_vel = time.monotonic()

    def _move_distance(
        self,
        request: MoveDistance.Request,
        response: MoveDistance.Response,
    ) -> MoveDistance.Response:
        amount = request.distance_m
        if not math.isfinite(amount) or abs(amount) < 0.01 or abs(amount) > self.MAX_DISTANCE:
            response.success = False
            response.message = f"distance must be between 0.01 and {self.MAX_DISTANCE:.1f} meters"
            return response

        goal = MotionGoal("move", amount)
        if not self._start_goal(goal):
            response.success = False
            response.message = "robot is busy"
            return response

        self._wait_for_goal(goal, abs(amount) / self.LINEAR_SPEED + 5.0)
        response.success = goal.success
        response.message = goal.message
        return response

    def _rotate_angle(
        self,
        request: RotateAngle.Request,
        response: RotateAngle.Response,
    ) -> RotateAngle.Response:
        amount = request.angle_deg
        if not math.isfinite(amount) or abs(amount) < 1.0 or abs(amount) > self.MAX_ANGLE_DEG:
            response.success = False
            response.message = f"angle must be between 1 and {self.MAX_ANGLE_DEG:.0f} degrees"
            return response

        goal = MotionGoal("turn", math.radians(amount))
        if not self._start_goal(goal):
            response.success = False
            response.message = "robot is busy"
            return response

        self._wait_for_goal(goal, abs(goal.amount) / self.ANGULAR_SPEED + 5.0)
        response.success = goal.success
        response.message = goal.message
        return response

    def _start_goal(self, goal: MotionGoal) -> bool:
        with self._lock:
            if self._goal is not None:
                return False
            self._linear_velocity = 0.0
            self._angular_velocity = 0.0
            self._goal = goal
            return True

    def _wait_for_goal(self, goal: MotionGoal, timeout: float) -> None:
        if goal.completed.wait(timeout):
            return
        with self._lock:
            if self._goal is goal:
                self._finish_goal(False, "motion timed out")

    def _stop(self, _request: Trigger.Request, response: Trigger.Response) -> Trigger.Response:
        with self._lock:
            if self._goal is not None:
                self._finish_goal(False, "motion stopped")
            self._linear_velocity = 0.0
            self._angular_velocity = 0.0
        response.success = True
        response.message = "robot stopped"
        return response

    def _reset_pose(self, _request: Trigger.Request, response: Trigger.Response) -> Trigger.Response:
        with self._lock:
            if self._goal is not None:
                self._finish_goal(False, "motion cancelled by reset")
            self._x = 0.0
            self._y = 0.0
            self._yaw = 0.0
            self._linear_velocity = 0.0
            self._angular_velocity = 0.0
            self._wheel_rotation = 0.0
            self._battery = 100.0
        response.success = True
        response.message = "pose and battery reset"
        return response

    def _finish_goal(self, success: bool, message: str) -> None:
        goal = self._goal
        if goal is None:
            return
        goal.success = success
        goal.message = message
        self._goal = None
        self._linear_velocity = 0.0
        self._angular_velocity = 0.0
        goal.completed.set()

    def _tick(self) -> None:
        now_monotonic = time.monotonic()
        with self._lock:
            dt = min(now_monotonic - self._last_tick, 0.1)
            self._last_tick = now_monotonic
            linear = self._linear_velocity
            angular = self._angular_velocity

            if self._goal is not None:
                goal = self._goal
                speed = self.LINEAR_SPEED if goal.kind == "move" else self.ANGULAR_SPEED
                remaining = abs(goal.amount) - goal.progress
                step = min(speed * dt, remaining)
                direction = 1.0 if goal.amount > 0 else -1.0
                if goal.kind == "move":
                    linear = direction * step / dt if dt > 0 else 0.0
                    angular = 0.0
                else:
                    linear = 0.0
                    angular = direction * step / dt if dt > 0 else 0.0
                goal.progress += step
            elif now_monotonic - self._last_cmd_vel > self.CMD_VEL_TIMEOUT:
                linear = 0.0
                angular = 0.0
                self._linear_velocity = 0.0
                self._angular_velocity = 0.0

            self._x, self._y, self._yaw = integrate_pose(
                self._x,
                self._y,
                self._yaw,
                linear,
                angular,
                dt,
            )
            self._wheel_rotation += linear * dt / 0.033
            self._battery = max(
                0.0,
                self._battery - (abs(linear) + 0.1 * abs(angular)) * dt * 0.02,
            )
            self._linear_velocity = linear
            self._angular_velocity = angular

            if self._goal is not None and self._goal.progress >= abs(self._goal.amount) - 1e-9:
                label = "distance reached" if self._goal.kind == "move" else "angle reached"
                self._finish_goal(True, label)

            self._publish_state()

    def _publish_state(self) -> None:
        stamp = self.get_clock().now().to_msg()
        half_yaw = self._yaw / 2.0
        qz = math.sin(half_yaw)
        qw = math.cos(half_yaw)

        self._pose_pub.publish(Pose2D(x=self._x, y=self._y, theta=self._yaw))

        odom = Odometry()
        odom.header.stamp = stamp
        odom.header.frame_id = "odom"
        odom.child_frame_id = "base_link"
        odom.pose.pose.position.x = self._x
        odom.pose.pose.position.y = self._y
        odom.pose.pose.orientation.z = qz
        odom.pose.pose.orientation.w = qw
        odom.twist.twist.linear.x = self._linear_velocity
        odom.twist.twist.angular.z = self._angular_velocity
        self._odom_pub.publish(odom)

        transform = TransformStamped()
        transform.header.stamp = stamp
        transform.header.frame_id = "odom"
        transform.child_frame_id = "base_link"
        transform.transform.translation.x = self._x
        transform.transform.translation.y = self._y
        transform.transform.rotation.z = qz
        transform.transform.rotation.w = qw
        self._tf.sendTransform(transform)

        battery = BatteryState()
        battery.header.stamp = stamp
        battery.percentage = self._battery / 100.0
        battery.voltage = 12.0 * battery.percentage
        self._battery_pub.publish(battery)

        joints = JointState()
        joints.header.stamp = stamp
        joints.name = ["left_wheel_joint", "right_wheel_joint"]
        turn_offset = self._yaw * 0.08 / 0.033
        joints.position = [self._wheel_rotation - turn_offset, self._wheel_rotation + turn_offset]
        self._joint_pub.publish(joints)

        status = {
            "x": round(self._x, 3),
            "y": round(self._y, 3),
            "yaw_deg": round(math.degrees(self._yaw), 1),
            "battery_percent": round(self._battery, 1),
            "motion": self._goal.kind if self._goal is not None else "idle",
            "linear_velocity": round(self._linear_velocity, 3),
            "angular_velocity": round(self._angular_velocity, 3),
        }
        self._status_pub.publish(String(data=json.dumps(status, separators=(",", ":"))))


def main(args=None) -> None:
    rclpy.init(args=args)
    node = DemoRobot()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        executor.shutdown()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

