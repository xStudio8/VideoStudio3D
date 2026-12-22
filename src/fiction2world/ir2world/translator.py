"""ScriptIR → WorldIR 主编排（Z-up 右手、米）。

本层只产出引擎无关的 WorldIR：不出现 /Game、bpy、Sequencer GUID。
坐标口径：IR = 右手 / Z-up / Y 前向 / 米（见 shared/units/coords.py）。
数据来源优先级：shot.raw["world"]（新 world 命名空间）> printfilm 字段兜底推导 > presets。
"""
from __future__ import annotations

import math

from fiction2world.shared.ir.common import (AssetKey, Keyframe, Rot3, Track, Transform,
                                            Vec3, new_id)
from fiction2world.shared.ir.script.episode import ScriptIR
from fiction2world.shared.ir.script.shot import ShotIR
from fiction2world.shared.ir.world.actor import ActorIR
from fiction2world.shared.ir.world.audio import AudioIR
from fiction2world.shared.ir.world.camera import CameraIR
from fiction2world.shared.ir.world.environment import EnvironmentIR
from fiction2world.shared.ir.world.light import LightIR
from fiction2world.shared.ir.world.sequence import SequenceIR, WorldIR
from fiction2world.ir2world.context import TranslateContext
from fiction2world.ir2world.cinematography.shot_size import shot_size_to_camera
from fiction2world.ir2world.lighting.mood import mood_to_lights
from fiction2world.script2ir.enums import norm_enum

_EYE_M = 1.6
_SUBJECT_EYE_M = 1.5
_FORMATION_OFFSET_M = 1.2
_WARN: list[str] = []


def last_warnings() -> list[str]:
    return list(_WARN)


def _warn(msg: str) -> None:
    if msg not in _WARN:
        _WARN.append(msg)


# ---------------------------------------------------------------------- 小工具
def _vec3(d, key, default=None):
    v = (d or {}).get(key)
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return Vec3(float(v[0]), float(v[1]), float(v[2]))
    return default


def _as_float(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _tf(node):
    """world.actors[].transform → Transform（position_m / facing_deg）。"""
    node = node or {}
    p = _vec3(node, "position_m", Vec3())
    facing = _as_float(node.get("facing_deg"), 0.0)
    rot = Rot3(yaw=facing)
    sc = _as_float(node.get("scale"), 1.0) or 1.0
    return Transform(location=p, rotation=rot, scale=Vec3(sc, sc, sc))


# ---------------------------------------------------------------------- 相机
def _build_camera(shot: ShotIR, wcam: dict, world: WorldIR) -> CameraIR:
    size = norm_enum("shot_size", (wcam or {}).get("shot_size") or shot.shot_size,
                     default=None)
    preset = shot_size_to_camera(size)
    c = CameraIR(id=f"cam_{shot.id}", transform=Transform())
    c.shot_size = size
    c.lens_mm = _as_float((wcam or {}).get("lens_mm"), preset.get("lens_mm", 35.0))
    c.fstop = _as_float((wcam or {}).get("fstop"), preset.get("fstop", 2.8))
    angle = norm_enum("camera_angle", (wcam or {}).get("angle") or shot.angle, default=None)
    move = norm_enum("camera_move",
                     (wcam or {}).get("movement", {}).get("type")
                     if isinstance((wcam or {}).get("movement"), dict) else None,
                     default=None) or norm_enum("camera_move", shot.movement, default=None)
    c.angle = angle
    c.movement = move

    # 机位：显式 position_m > look_at+距离反算 > 由主体与景别距离反算
    pos = _vec3(wcam, "position_m")
    look = (wcam or {}).get("look_at") or {}
    target_id = look.get("target")
    off = _vec3(look, "offset_m", Vec3(0, 0, _SUBJECT_EYE_M))
    dist = float(preset.get("distance_m", 3.5))
    if pos is None and target_id:
        tp = _actor_pos(world, target_id)
        if tp is not None:
            pos = Vec3(tp.x, tp.y - dist, _EYE_M)
    c.transform.location = pos or Vec3(0.0, -dist, _EYE_M)
    if target_id:
        tp = _actor_pos(world, target_id)
        c.look_at = Vec3(tp.x + off.x, tp.y + off.y,
                         (tp.z if tp else 0.0) + off.z) if tp else None
        c.focus_target = target_id if (wcam.get("dof") or {}).get("enabled", True) else None
    if not c.look_at:
        # 没有注视目标时，朝场景前方（-Y 的反方向即 +Y）
        yaw = math.degrees(math.atan2(c.transform.location.y, c.transform.location.x))
        c.transform.rotation = Rot3(yaw=yaw)
    # 运镜 → 位移/焦段曲线
    mv = (wcam or {}).get("movement") or {}
    if isinstance(mv, dict) and mv.get("type") and mv.get("type") != "static":
        sp = _vec3(mv, "start_position_m")
        ep_ = _vec3(mv, "end_position_m")
        if sp and ep_:
            dur = shot.time_range.duration or 3.0
            c.tracks.append(Track(
                target=f"{c.id}.transform.location", value_type="vec3",
                keyframes=[Keyframe(time=0.0, value=sp, interp="cubic_in_out"),
                           Keyframe(time=dur, value=ep_, interp="cubic_in_out")]))
        l0, l1 = _as_float(mv.get("start_lens_mm")), _as_float(mv.get("end_lens_mm"))
        if l0 and l1:
            dur = shot.time_range.duration or 3.0
            c.tracks.append(Track(
                target=f"{c.id}.lens_mm", value_type="float",
                keyframes=[Keyframe(time=0.0, value=l0), Keyframe(time=dur, value=l1)]))
    return c


def _actor_pos(world: WorldIR, ref: str):
    for a in world.actors:
        if a.id == ref or a.name == ref or (a.role_name == ref):
            return a.transform.location
    return None


# ---------------------------------------------------------------------- 灯光
def _build_lights(shot: ShotIR, wlight: dict):
    mood = norm_enum("mood", (wlight or {}).get("mood") or shot.mood, default=None)
    lights = mood_to_lights(mood)
    key = (wlight or {}).get("key") or {}
    if key:
        az = _as_float(key.get("azimuth_deg"), 35.0)
        el = _as_float(key.get("elevation_deg"), 40.0)
        dist = _as_float(key.get("distance_m"), 6.0)
        rad = math.radians(az)
        int_ = math.radians(el)
        pos = Vec3(dist * math.cos(int_) * math.cos(rad),
                   dist * math.cos(int_) * math.sin(rad),
                   dist * math.sin(int_))
        for l in lights:
            if l.role == "key":
                l.transform.location = pos
                l.intensity_lux = _as_float(key.get("intensity_lumen"), l.intensity_lux)
                l.color_temp_k = _as_float(key.get("color_temp_k"), l.color_temp_k)
    # practicals：场景灯光预设中的实体灯
    for pid in (wlight or {}).get("practicals_enabled") or []:
        lights.append(LightIR(id=new_id("light"), name=pid, role="practical",
                              light_type="point", intensity_lux=400.0,
                              color_temp_k=2400.0))
    return lights, mood


# ---------------------------------------------------------------------- 环境
_WEATHER = {"mist": "fog", "sandstorm": "sandstorm", "cloudy": "cloudy",
            "overcast": "overcast", "storm": "storm", "clear": "none",
            "rain": "rain", "snow": "snow", "fog": "fog"}
_TOD = {"dawn": 6.0, "morning": 9.0, "noon": 12.0, "afternoon": 15.0,
        "dusk": 18.0, "evening": 20.0, "night": 23.0, "midnight": 0.0}


def _build_environment(shot: ShotIR, wenv: dict, scene_env: dict):
    wenv = wenv or {}
    weather = norm_enum("weather", wenv.get("weather") or (scene_env or {}).get("default_weather"),
                        default=None)
    tod = norm_enum("time_of_day", wenv.get("time_of_day") or shot.time_of_day, default=None)
    env = EnvironmentIR()
    atm: dict = {}
    if weather:
        from fiction2world.ir2world.environment.weather import weather_preset
        atm = weather_preset(weather)
    env.weather = _WEATHER.get(weather, "none")
    dens = _as_float(wenv.get("fog_density_override"),
                     _as_float((scene_env or {}).get("fog_density"), 0.02))
    env.fog_enabled = dens is not None and dens > 0
    env.fog_density = dens if dens is not None else float(atm.get("fog_density", 0.02))
    if atm.get("fog_color") is not None:
        env.fog_color = atm["fog_color"]
    env.time_of_day = _TOD.get(tod, 23.0)
    env.sky_mode = "night" if (env.time_of_day >= 20 or env.time_of_day <= 5) else "clear"
    env.exposure_ev = _as_float(wenv.get("exposure_bias"),
                                float(atm.get("exposure_ev", 0.0)) or 0.0)
    env.white_balance_k = float(atm.get("white_balance_k", 6500.0))
    env.saturation = float(atm.get("saturation", 1.0))
    env.vignette = float(atm.get("vignette", 0.1))
    for p in (scene_env or {}).get("particles") or []:
        if p.get("id"):
            env.vfx_assets.append(AssetKey(kind="vfx", name=p["id"]))
    return env


# ---------------------------------------------------------------------- 音频
def _build_audio(shot: ShotIR, waudio: dict):
    out: list[AudioIR] = []
    for d in shot.dialogues:
        a = AudioIR(audio_type="dialogue", speaker=d.speaker, text=d.text,
                    emotion=d.emotion, start=d.time_range.start, end=d.time_range.end,
                    lip_sync_target=d.speaker if d.speaker != "旁白" else None)
        out.append(a)
    waudio = waudio or {}
    amb = waudio.get("ambience") or {}
    if amb.get("asset_key"):
        out.append(AudioIR(audio_type="ambience", asset=AssetKey(kind="audio",
                   name=amb["asset_key"]), volume=_as_float(amb.get("volume"), 0.3),
                   loop=bool(amb.get("loop", True))))
    bgm = waudio.get("bgm") or {}
    if bgm.get("asset_key"):
        out.append(AudioIR(audio_type="bgm", asset=AssetKey(kind="audio",
                   name=bgm["asset_key"]), volume=_as_float(bgm.get("volume"), 0.25),
                   loop=True))
    for i, sfx in enumerate(waudio.get("sfx") or []):
        if not sfx.get("asset_key"):
            continue
        t = _as_float(sfx.get("at_s"), 0.0) or 0.0
        a = AudioIR(audio_type="sfx", asset=AssetKey(kind="audio", name=sfx["asset_key"]),
                    start=t, end=t + 1.0, volume=_as_float(sfx.get("volume"), 0.4),
                    spatial=bool(sfx.get("position_m")))
        if sfx.get("position_m"):
            a.tracks = [Track(target=f"{new_id('sfx')}.location", value_type="vec3",
                              keyframes=[Keyframe(time=t, value=_vec3(sfx, "position_m"))])]
        out.append(a)
    return out


# ---------------------------------------------------------------------- 站位
def _resolve_blocking(world: WorldIR, actors_cfg: list, shot: ShotIR):
    """按 formation_slot 在缺少显式坐标时给出 X 轴对称站位。"""
    slots = [a.get("blocking", {}).get("formation_slot") for a in actors_cfg]
    if "left" in slots or "right" in slots:
        order = ["left", "right", "center", "front", "back"]
    else:
        order = ["center", "left", "right", "front", "back"]
    used = 0
    for a, act in zip(actors_cfg, [None] * len(actors_cfg)):
        pass
    for a in actors_cfg:
        act = _find_actor(world, a.get("actor_id"))
        if act is None:
            continue
        if a.get("transform", {}).get("position_m"):
            continue  # 显式坐标优先
        slot = a.get("blocking", {}).get("formation_slot")
        if not slot:
            slot = order[min(used, len(order) - 1)]
        used += 1
        x = {"left": -_FORMATION_OFFSET_M, "right": _FORMATION_OFFSET_M,
             "center": 0.0, "front": 0.0, "back": 0.0}.get(slot, 0.0)
        y = {"front": -_FORMATION_OFFSET_M, "back": _FORMATION_OFFSET_M}.get(slot, 0.0)
        act.transform.location = Vec3(x, y, 0.0)
        tgt = a.get("blocking", {}).get("facing_target")
        if tgt:
            op = _actor_pos(world, tgt)
            if op is not None:
                ang = math.degrees(math.atan2(op.y - y, op.x - x))
                act.transform.rotation = Rot3(yaw=ang)


def _find_actor(world: WorldIR, ref):
    for a in world.actors:
        if a.id == ref or a.name == ref or a.role_name == ref:
            return a
    return None


# ---------------------------------------------------------------------- 主入口
def translate(script: ScriptIR, *, ctx: TranslateContext | None = None) -> WorldIR:
    _WARN.clear()
    ctx = ctx or TranslateContext()
    world = WorldIR(title=script.title)
    world.fps = float((script.meta.extra or {}).get("fps", 24.0) or 24.0)
    t_cursor = 0.0
    for ep in script.episodes:
        for shot in ep.shots:
            dur = shot.time_range.duration or 3.0
            raw = dict(shot.meta.extra or {})
            w = dict(raw.get("world") or {})
            scene_env = (script.locations.get(shot.location or "", {}) or {})
            scene_env = dict(scene_env) if isinstance(scene_env, dict) else {}

            seq = SequenceIR(id=f"seq_{shot.id}", name=shot.id or f"SH{shot.index:03d}",
                             time_range=shot.time_range,
                             shot_size=norm_enum("shot_size", w.get("camera", {}).get("shot_size")
                                                 or shot.shot_size, default=None),
                             camera_angle=norm_enum("camera_angle", w.get("camera", {}).get("angle")
                                                    or shot.angle, default=None),
                             camera_move=norm_enum("camera_move", w.get("camera", {}).get("movement", {})
                                                   .get("type") if isinstance(w.get("camera", {})
                                                   .get("movement"), dict) else None
                                                   or shot.movement, default=None),
                             fps=world.fps)
            seq.time_range.start = t_cursor
            seq.time_range.end = t_cursor + dur

            # 角色
            actors_cfg = w.get("actors") or []
            for name in shot.characters:
                if name not in ctx.char_actor:
                    aid = ctx.next_id("actor")
                    ctx.char_actor[name] = aid
                    info = script.characters.get(name, {}) or {}
                    world.actors.append(ActorIR(
                        id=aid, name=name, role_name=name,
                        asset=AssetKey(kind="characters",
                                       name=(info.get("asset") or info.get("id") or name)),
                        transform=Transform()))
            # 显式 world.actors 的 transform 覆盖
            for a in actors_cfg:
                act = _find_actor(world, a.get("actor_id") or a.get("asset_key"))
                if act is None:
                    nm = a.get("actor_id")
                    act = _find_actor(world, nm)
                if act is not None:
                    if a.get("transform"):
                        act.transform = _tf(a["transform"] if False else a.get("transform"))
                    if a.get("wardrobe_variant"):
                        act.material_params["wardrobe_variant"] = a["wardrobe_variant"]
                    for c in (a.get("animation") or {}).get("clips") or []:
                        if c.get("asset_key"):
                            act.clips.append(c["asset_key"])
            _resolve_blocking(world, actors_cfg, shot)

            # 相机
            cam = _build_camera(shot, w.get("camera"), world)
            seq.cameras.append(cam)
            seq.active_camera = cam.id
            world.cameras.append(cam)

            # 灯光
            lights, mood = _build_lights(shot, w.get("lighting"))
            seq.lights.extend(lights)
            world.lights.extend(lights)

            # 环境
            env = _build_environment(shot, w.get("environment"), scene_env.get("environment")
                                     if isinstance(scene_env, dict) else {})
            seq.environment = env
            if not world.environment.time_of_day:
                world.environment = env

            # 音频 / 台词
            for a in _build_audio(shot, w.get("audio")):
                seq.audios.append(a)
                world.audios.append(a)

            # 口型/表情/注视备注
            for a in actors_cfg:
                act = _find_actor(world, a.get("actor_id"))
                if act is None:
                    continue
                gz = (a.get("animation") or {}).get("gaze") or {}
                if gz.get("target"):
                    act.gaze_target = gz["target"]
                ex = a.get("expression") or {}
                if ex.get("base"):
                    from fiction2world.shared.ir.common import Meta
                    act.meta = Meta(extra={"emotion": ex["base"], "intensity": ex.get("intensity")})

            # continuity：导出跨镜状态
            cont = w.get("continuity") or {}
            exp = cont.get("exports") or {}
            notes = ctx.notes.setdefault(shot.id, {})
            notes["continuity_inherit"] = cont.get("inherit_from")
            notes["continuity_exports"] = exp
            notes["talking_head"] = shot.dialogues[0].speaker if shot.dialogues else None
            if raw.get("narration") or shot.description:
                notes["narration"] = raw.get("narration") or shot.description
            if w:
                notes["world_raw"] = w
            seq.tracks.extend(_dialogue_tracks(shot, cam.id))
            world.sequences.append(seq)
            t_cursor += dur
    return world


def _dialogue_tracks(shot: ShotIR, cam_id: str):
    """说话人作为镜头“看点”布尔轨（Track 只承载数值/布尔）。"""
    out = []
    for d in shot.dialogues:
        out.append(Track(target=f"{cam_id}.focus_target", value_type="bool",
                         keyframes=[Keyframe(time=d.time_range.start, value=1.0),
                                    Keyframe(time=d.time_range.end, value=1.0)]))
    return out
