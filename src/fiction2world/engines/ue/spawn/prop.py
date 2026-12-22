from __future__ import annotations
from fiction2world.engines.ue.units.coords import convert_point, convert_rotation
from fiction2world.engines.ue.units.length import m_to_cm


def spawn_prop(adapter, prop) -> str:
    path = adapter.resolver.resolve(prop.asset) if adapter.resolver else prop.asset.name
    loc = convert_point(prop.transform.location, "IR", "ue")
    rot = convert_rotation(prop.transform.rotation, "IR", "ue")
    adapter.bridge.call("spawn_static_mesh", asset_path=path,
                        location=(m_to_cm(loc.x), m_to_cm(loc.y), m_to_cm(loc.z)),
                        rotation=(rot.x, rot.y, rot.z), label=prop.id)
    return f"ue://prop/{prop.id}"
