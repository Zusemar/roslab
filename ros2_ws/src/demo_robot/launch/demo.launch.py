from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    rosbridge = IncludeLaunchDescription(
        AnyLaunchDescriptionSource(
            [FindPackageShare("rosbridge_server"), "/launch/rosbridge_websocket_launch.xml"]
        ),
        launch_arguments={"port": "9090"}.items(),
    )
    robot = Node(package="demo_robot", executable="emulator", output="screen")
    return LaunchDescription([rosbridge, robot])

