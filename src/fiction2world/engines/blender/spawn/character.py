from __future__ import annotations
from fiction2world.engines.blender.units.coords import convert_point, convert_rotation


def spawn_character(adapter, actor) -> str:
    path = adapter.bindings.get("characters", {}).get(actor.asset.name, actor.asset.name)
    loc = convert_point(actor.transform.location, "IR", "blender")
    rot = convert_rotation(actor.transform.rotation, "IR", "blender")
    adapter.bridge.call("object.asset_append", filepath=path, name=actor.name or actor.id,
                        location=(loc.x, loc.y, loc.z), rotation=(rot.x, rot.y, rot.z))
    return f"blender://object/{actor.id}"
