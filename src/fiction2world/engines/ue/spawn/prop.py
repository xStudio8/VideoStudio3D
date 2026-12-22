from __future__ import annotations
def _to_rot3(r):
    return r if isinstance(r, _R3) else _R3(*r)


def _rz(r, i):
    if isinstance(r, (tuple, list)): return r[i]
    return (r.pitch, r.yaw, r.roll)[i]

from fiction2world.shared.ir.common import Rot3 as _R3
from fiction2world.shared.units.coords import convert_point, convert_rotation
from fiction2world.shared.units.length import m_to_cm


def spawn_prop(adapter, prop) -> str:
    path = adapter.resolver.resolve(prop.asset) if adapter.resolver else prop.asset.name
    loc = convert_point(prop.transform.location, "IR", "ue")
    rot = _to_rot3(convert_rotation(prop.transform.rotation, "IR", "ue"))
    adapter.bridge.call("spawn_static_mesh", asset_path=path,
                        location=(m_to_cm(loc.x), m_to_cm(loc.y), m_to_cm(loc.z)),
                        rotation=(_rz(rot, 0), _rz(rot, 1), _rz(rot, 2)), label=prop.id)
    return f"ue://prop/{prop.id}"
