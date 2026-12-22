"""角色生成：AssetKey → /Game 路径 → SpawnActor。"""
from __future__ import annotations
from fiction2world.engines.ue.units.coords import convert_rotation, convert_point
from fiction2world.engines.ue.units.length import m_to_cm


def spawn_character(adapter, actor) -> str:
    path = adapter.resolver.resolve(actor.asset) if adapter.resolver else actor.asset.name
    loc = convert_point(actor.transform.location, "IR", "ue")
    rot = convert_rotation(actor.transform.rotation, "IR", "ue")
    h = adapter.bridge.call("spawn_actor", asset_path=path,
        location=(m_to_cm(loc.x), m_to_cm(loc.y), m_to_cm(loc.z)),
        rotation=(rot.x, rot.y, rot.z), label=actor.name or actor.id)
    return f"ue://actor/{actor.id}"
