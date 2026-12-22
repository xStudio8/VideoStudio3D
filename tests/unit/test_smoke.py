from fiction2world.shared.ir import ScriptIR, EpisodeIR, ShotIR, DialogueIR
from fiction2world.shared.ir.common import TimeRange
from fiction2world.ir2world import translate
from fiction2world.engines import get, list_engines


def make_script():
    return ScriptIR(
        title='测试',
        characters={'林风': {'asset': 'linfeng'}},
        locations={'书房': {'mood': '温暖'}},
        episodes=[
            EpisodeIR(
                index=1,
                shots=[
                    ShotIR(
                        index=0,
                        shot_size='特写',
                        characters=['林风'],
                        location='书房',
                        time_range=TimeRange(start=0.0, end=4.0),
                        mood='温暖',
                        dialogues=[DialogueIR(speaker='林风', text='你好')],
                    ),
                ],
            ),
        ],
    )


def test_translate():
    w = translate(make_script())
    assert len(w.actors) == 1 and len(w.cameras) == 1
    assert w.cameras[0].lens_mm == 85
    assert w.sequences[0].tracks[0].target == 'cam_sh000.focus_target'
    assert w.sequences[0].tracks[0].keyframes[0].value == 1.0
    assert any(l.color_temp_k == 3200 for l in w.lights)


def test_asset_key_only():
    """WorldIR 只允许逻辑键，不允许引擎路径。"""
    import json
    w = translate(make_script())
    s = json.dumps(w.model_dump())
    assert '/Game' not in s and 'bpy' not in s


def test_mock_engine():
    assert 'mock' in list_engines()
    a = get('mock')
    w = translate(make_script())
    a.setup_project({})
    a.spawn_actors(w)
    a.build_sequences(w, a.handles)
    a.save('out/test_scene.json')
    assert a.handles


def test_coords():
    from fiction2world.shared.units.coords import convert_point
    v = convert_point((1.0, 2.0, 3.0), 'IR', 'UE')
    # IR(x,y,z)=(1,2,3), Y-up→Z-up 轴序(0,2,1)，米→厘米
    assert (v.x, v.y, v.z) == (100.0, 300.0, 200.0)
    b = convert_point((1.0, 2.0, 3.0), 'IR', 'Blender')
    assert (b.x, b.y, b.z) == (1.0, -3.0, 2.0)


def test_timebase_ticks():
    """tick_resolution=240，24fps 下 240 tick = 24 帧。"""
    from fiction2world.shared.units.timebase import ticks_to_frames
    assert ticks_to_frames(240, 24.0) == 24
    assert ticks_to_frames(10, 24.0) == 1
