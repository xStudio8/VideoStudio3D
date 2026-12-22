from __future__ import annotations
from fiction2world.engines.blender.units.coords import convert_point, convert_rotation


def spawn_prop(adapter, prop) -> str:
    path = adapter.bindings.get("props", {}).get(prop.asset.name, prop.asset.name)
    loc = convert_point(prop.transform.location, "IR", "blender")
    rot = convert_rotation(prop.transform.rotation, "IR", "blender")
    adapter.bridge.call("object.asset_append", filepath=path, name=prop.id,
                        location=(loc.x, loc.y, loc.z), rotation=(rot.x, rot.y, rot.z))
    return f"blender://object/{prop.id}"
