from __future__ import annotations
from fiction2world.engines.blender.units.coords import convert_point, convert_rotation
from fiction2world.engines.lighting.light_node import temperature_to_blender


def spawn_light(adapter, light) -> str:
    loc = convert_point(light.transform.location, "IR", "blender")
    rot = convert_rotation(light.transform.rotation, "IR", "blender")
    color = temperature_to_blender(light)
    adapter.bridge.call("object.light_add", type=light.type,
                        location=(loc.x, loc.y, loc.z), rotation=(rot.x, rot.y, rot.z),
                        energy=light.intensity, color=color, label=light.id)
    return f"blender://light/{light.id}"
