FROM ros:jazzy-ros-base

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    ros-jazzy-rosbridge-suite \
    ros-jazzy-rosidl-default-generators \
    ros-jazzy-tf2-ros \
    && rm -rf /var/lib/apt/lists/*

COPY ros2_ws/src /ros2_ws/src
WORKDIR /ros2_ws
RUN . /opt/ros/jazzy/setup.sh && colcon build --symlink-install

COPY web /web
COPY docker/ros2/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8080 9090
ENTRYPOINT ["/entrypoint.sh"]
CMD ["ros2", "launch", "demo_robot", "demo.launch.py"]

