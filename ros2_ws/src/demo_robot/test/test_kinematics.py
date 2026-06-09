import math
import unittest

from demo_robot.kinematics import clamp, integrate_pose, normalize_angle


class KinematicsTest(unittest.TestCase):
    def test_integrates_straight_motion(self) -> None:
        x, y, yaw = integrate_pose(0.0, 0.0, 0.0, 0.5, 0.0, 2.0)
        self.assertAlmostEqual(x, 1.0)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(yaw, 0.0)

    def test_integrates_quarter_circle(self) -> None:
        x, y, yaw = integrate_pose(0.0, 0.0, 0.0, 1.0, math.pi / 2, 1.0)
        radius = 2.0 / math.pi
        self.assertAlmostEqual(x, radius)
        self.assertAlmostEqual(y, radius)
        self.assertAlmostEqual(yaw, math.pi / 2)

    def test_normalizes_and_clamps(self) -> None:
        self.assertAlmostEqual(normalize_angle(3 * math.pi), math.pi)
        self.assertEqual(clamp(4.0, -1.0, 1.0), 1.0)
        self.assertEqual(clamp(-4.0, -1.0, 1.0), -1.0)


if __name__ == "__main__":
    unittest.main()

