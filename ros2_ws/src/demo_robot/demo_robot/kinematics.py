import math


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


def normalize_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def integrate_pose(
    x: float,
    y: float,
    yaw: float,
    linear_velocity: float,
    angular_velocity: float,
    dt: float,
) -> tuple[float, float, float]:
    if dt < 0:
        raise ValueError("dt must be non-negative")

    if abs(angular_velocity) < 1e-9:
        x += linear_velocity * math.cos(yaw) * dt
        y += linear_velocity * math.sin(yaw) * dt
    else:
        next_yaw = yaw + angular_velocity * dt
        radius = linear_velocity / angular_velocity
        x += radius * (math.sin(next_yaw) - math.sin(yaw))
        y -= radius * (math.cos(next_yaw) - math.cos(yaw))
        yaw = next_yaw

    return x, y, normalize_angle(yaw)

