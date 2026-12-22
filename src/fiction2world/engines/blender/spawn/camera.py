from __future__ import annotations
from fiction2world.engines.blender.units.coords import convert_point, convert_rotation


def spawn_camera(adapter, cam) -> str:
    loc = convert_point(cam.transform.location, "IR", "blender")
    rot = convert_rotation(cam.transform.rotation, "IR", "blender")
    adapter.bridge.call("object.camera_add", location=(loc.x, loc.y, loc.z),
                        rotation=(rot.x, rot.y, rot.z), lens=cam.lens_mm,
                        sensor_width=cam.sensor_w, fstop=cam.fstop, label=cam.id)
    return f"blender://camera/{cam.id}"
