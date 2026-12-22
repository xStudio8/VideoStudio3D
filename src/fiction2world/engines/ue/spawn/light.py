from __future__ import annotations
from fiction2world.engines.ue.units.coords import convert_point, convert_rotation
from fiction2world.engines.ue.units.length import m_to_cm
from fiction2world.engines.ue.units.color import temperature_to_rgb


def spawn_light(adapter, light) -> str:
    loc = convert_point(light.transform.location, "IR", "ue")
    rot = convert_rotation(light.transform.rotation, "IR", "ue")
    rgb = light.color
    if getattr(light, "color_temp_k", None) and not adapter.capability.native_temperature_light:
        rgb = temperature_to_rgb(light.color_temp_k)
    adapter.bridge.call("spawn_light", type=light.type,
                        location=(m_to_cm(loc.x), m_to_cm(loc.y), m_to_cm(loc.z)),
                        rotation=(rot.x, rot.y, rot.z), intensity=light.intensity,
                        color=rgb, label=light.id)
    return f"ue://light/{light.id}"
