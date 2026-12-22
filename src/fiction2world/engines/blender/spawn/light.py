from __future__ import annotations
def _to_rot3(r):
    return r if isinstance(r, _R3) else _R3(*r)


def _rz(r, i):
    if isinstance(r, (tuple, list)): return r[i]
    return (r.pitch, r.yaw, r.roll)[i]

from fiction2world.shared.ir.common import Rot3 as _R3
from fiction2world.shared.units.coords import convert_point, convert_rotation
from fiction2world.engines.blender.lighting.light_node import temperature_to_blender


def spawn_light(adapter, light) -> str:
    loc = convert_point(light.transform.location, "IR", "blender")
    rot = _to_rot3(convert_rotation(light.transform.rotation, "IR", "blender"))
    color = temperature_to_blender(light)
    adapter.bridge.call("object.light_add", type=getattr(light, 'light_type', None) or getattr(light, 'camera_type', ''),
                        location=(loc.x, loc.y, loc.z), rotation=(_rz(rot, 0), _rz(rot, 1), _rz(rot, 2)),
                        energy=light.intensity_lux, color=color, label=light.id)
    return f"blender://light/{light.id}"
