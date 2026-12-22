from __future__ import annotations
def _to_rot3(r):
    return r if isinstance(r, _R3) else _R3(*r)


def _rz(r, i):
    if isinstance(r, (tuple, list)): return r[i]
    return (r.pitch, r.yaw, r.roll)[i]

from fiction2world.shared.ir.common import Rot3 as _R3
from fiction2world.shared.units.coords import convert_point, convert_rotation


def spawn_camera(adapter, cam) -> str:
    loc = convert_point(cam.transform.location, "IR", "blender")
    rot = _to_rot3(convert_rotation(cam.transform.rotation, "IR", "blender"))
    adapter.bridge.call("object.camera_add", location=(loc.x, loc.y, loc.z),
                        rotation=(getattr(rot, 'pitch', None), getattr(rot, 'yaw', None), getattr(rot, 'roll', None)) if not isinstance(rot, (tuple, list)) else tuple(rot), lens=cam.lens_mm,
                        sensor_width=cam.sensor_width_mm, fstop=cam.fstop, label=cam.id)
    return f"blender://camera/{cam.id}"
