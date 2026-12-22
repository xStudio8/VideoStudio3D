from __future__ import annotations


def temperature_to_blender(light) -> tuple:
    rgb = getattr(light, "color", None)
    if getattr(light, "color_temp_k", None):
        from fiction2world.engines.blender.units.color import temperature_to_rgb
        c = temperature_to_rgb(light.color_temp_k)
        return (c.r, c.g, c.b)
    return (rgb.r, rgb.g, rgb.b) if rgb else (1.0, 1.0, 1.0)
