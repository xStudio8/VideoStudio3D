"""角色生成：AssetKey → /Game 路径 → SpawnActor。"""
from __future__ import annotations
def _to_rot3(r):
    return r if isinstance(r, _R3) else _R3(*r)


def _rz(r, i):
    if isinstance(r, (tuple, list)): return r[i]
    return (r.pitch, r.yaw, r.roll)[i]

from fiction2world.shared.ir.common import Rot3 as _R3
from fiction2world.shared.units.coords import convert_rotation, convert_point
from fiction2world.shared.units.length import m_to_cm


def spawn_character(adapter, actor) -> str:
    path = adapter.resolver.resolve(actor.asset) if adapter.resolver else actor.asset.name
    loc = convert_point(actor.transform.location, "IR", "ue")
    rot = _to_rot3(convert_rotation(actor.transform.rotation, "IR", "ue"))
    h = adapter.bridge.call("spawn_actor", asset_path=path,
        location=(m_to_cm(loc.x), m_to_cm(loc.y), m_to_cm(loc.z)),
        rotation=(_rz(rot, 0), _rz(rot, 1), _rz(rot, 2)), label=actor.name or actor.id)
    return f"ue://actor/{actor.id}"
