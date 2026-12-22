from __future__ import annotations
def _to_rot3(r):
    return r if isinstance(r, _R3) else _R3(*r)


def _rz(r, i):
    if isinstance(r, (tuple, list)): return r[i]
    return (r.pitch, r.yaw, r.roll)[i]

from fiction2world.shared.ir.common import Rot3 as _R3
from fiction2world.shared.units.coords import convert_point, convert_rotation


def spawn_character(adapter, actor) -> str:
    path = adapter.bindings.get("characters", {}).get(actor.asset.name, actor.asset.name)
    loc = convert_point(actor.transform.location, "IR", "blender")
    rot = _to_rot3(convert_rotation(actor.transform.rotation, "IR", "blender"))
    adapter.bridge.call("object.asset_append", filepath=path, name=actor.name or actor.id,
                        location=(loc.x, loc.y, loc.z), rotation=(_rz(rot, 0), _rz(rot, 1), _rz(rot, 2)))
    return f"blender://object/{actor.id}"
