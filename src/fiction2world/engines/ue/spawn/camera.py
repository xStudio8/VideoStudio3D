from __future__ import annotations
from fiction2world.engines.ue.units.coords import convert_point, convert_rotation
from fiction2world.engines.ue.units.length import m_to_cm


def spawn_camera(adapter, cam) -> str:
    loc = convert_point(cam.transform.location, "IR", "ue")
    rot = convert_rotation(cam.transform.rotation, "IR", "ue")
    adapter.bridge.call("spawn_cine_camera", location=(m_to_cm(loc.x), m_to_cm(loc.y), m_to_cm(loc.z)),
                        rotation=(rot.x, rot.y, rot.z), lens_mm=cam.lens_mm,
                        sensor_w_mm=cam.sensor_w, fstop=cam.fstop, label=cam.id)
    return f"ue://camera/{cam.id}"
