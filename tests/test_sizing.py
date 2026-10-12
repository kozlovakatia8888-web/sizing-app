import unittest

from sizing_app.core.models import Device
from sizing_app.core.sizing import (
    check_compatibility,
    STATUS_OK,
    STATUS_LIMITED,
    STATUS_INCOMPATIBLE,
)


def make_device(**overrides):
    values = {
        "model": "TEST-001",
        "type": "coriolis",
        "min_flow": 1.0,
        "max_flow": 100.0,
        "min_temp": -20.0,
        "max_temp": 150.0,
        "max_pressure": 16.0,
    }
    values.update(overrides)
    return Device(**values)


def check(device, **overrides):
    params = {
        "flow": 10.0,
        "temp": 20.0,
        "pressure": 2.0,
        "density": 1000.0,
        "viscosity": 1.0,
        "sound_speed": 1480.0,
        "conductivity": 500.0,
        "pipe_outer_mm": 100.0,
        "pipe_wall_mm": 2.0,
    }
    params.update(overrides)
    return check_compatibility(device=device, **params)


class TestSizing(unittest.TestCase):

    def test_valid_general_parameters(self):
        status, _ = check(make_device())
        self.assertEqual(status, STATUS_OK)

    def test_flow_below_range(self):
        status, _ = check(make_device(), flow=0.5)
        self.assertEqual(status, STATUS_INCOMPATIBLE)

    def test_flow_above_range(self):
        status, _ = check(make_device(), flow=101.0)
        self.assertEqual(status, STATUS_INCOMPATIBLE)

    def test_nan_flow_is_rejected(self):
        status, _ = check(make_device(), flow=float("nan"))
        self.assertEqual(status, STATUS_INCOMPATIBLE)

    def test_infinite_pressure_is_rejected(self):
        status, _ = check(
            make_device(),
            pressure=float("inf"),
        )
        self.assertEqual(status, STATUS_INCOMPATIBLE)

    def test_negative_density_is_rejected(self):
        status, _ = check(make_device(), density=-1.0)
        self.assertEqual(status, STATUS_INCOMPATIBLE)

    def test_invalid_vortex_geometry_is_rejected(self):
        device = make_device(type="vortex", min_reynolds=20000)
        status, _ = check(
            device,
            pipe_outer_mm=10.0,
            pipe_wall_mm=5.0,
        )
        self.assertEqual(status, STATUS_INCOMPATIBLE)

    def test_vortex_without_reynolds_limit_is_limited(self):
        device = make_device(type="vortex", min_reynolds=None)
        status, _ = check(device)
        self.assertEqual(status, STATUS_LIMITED)

    def test_ultrasonic_without_upper_bound_is_limited(self):
        device = make_device(
            type="ultrasonic",
            min_sound_speed=100.0,
            max_sound_speed=None,
        )
        status, _ = check(device)
        self.assertEqual(status, STATUS_LIMITED)

    def test_electromagnetic_low_conductivity_is_limited(self):
        device = make_device(
            type="electromagnetic",
            min_conductivity=100.0,
        )
        status, _ = check(device, conductivity=10.0)
        self.assertEqual(status, STATUS_LIMITED)


if __name__ == "__main__":
    unittest.main()