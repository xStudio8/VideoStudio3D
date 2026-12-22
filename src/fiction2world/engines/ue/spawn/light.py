from __future__ import annotations
def _to_rot3(r):
    return r if isinstance(r, _R3) else _R3(*r)


def _rz(r, i):
    if isinstance(r, (tuple, list)): return r[i]
    return (r.pitch, r.yaw, r.roll)[i]

from fiction2world.shared.ir.common import Rot3 as _R3
from fiction2world.shared.units.coords import convert_point, convert_rotation
from fiction2world.shared.units.length import m_to_cm
from fiction2world.shared.units.color import temperature_to_rgb


def spawn_light(adapter, light) -> str:
    loc = convert_point(light.transform.location, "IR", "ue")
    rot = _to_rot3(convert_rotation(light.transform.rotation, "IR", "ue"))
    rgb = light.color_temp_k
    if getattr(light, "color_temp_k", None) and not adapter.capability.native_temperature_light:
        rgb = temperature_to_rgb(light.color_temp_k)
    adapter.bridge.call("spawn_light", type=getattr(light, 'light_type', None) or getattr(light, 'camera_type', ''),
                        location=(m_to_cm(loc.x), m_to_cm(loc.y), m_to_cm(loc.z)),
                        rotation=(_rz(rot, 0), _rz(rot, 1), _rz(rot, 2)), intensity=light.intensity_lux,
                        color=rgb, label=light.id)
    return f"ue://light/{light.id}"
