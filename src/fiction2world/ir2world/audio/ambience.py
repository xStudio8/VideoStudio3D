"""环境音 / BGM / SFX → AudioIR 列表（引擎无关）。"""
from __future__ import annotations
from fiction2world.shared.ir.world.audio import AudioIR


def audio_block_to_ir(audio: dict | None) -> list[AudioIR]:
    out: list[AudioIR] = []
    if not isinstance(audio, dict):
        return out
    a = audio.get("ambience")
    if isinstance(a, dict) and a.get("asset_key"):
        out.append(AudioIR(audio_type="ambience", asset=_ak(a["asset_key"]),
                           volume=float(a.get("volume", 0.3)), spatial=False))
    b = audio.get("bgm")
    if isinstance(b, dict) and b.get("asset_key"):
        out.append(AudioIR(audio_type="bgm", asset=_ak(b["asset_key"]),
                           volume=float(b.get("volume", 0.25))))
    for i, s in enumerate(audio.get("sfx") or []):
        if isinstance(s, dict) and s.get("asset_key"):
            out.append(AudioIR(audio_type="sfx", asset=_ak(s["asset_key"]),
                               start=float(s.get("at_s", 0.0)), volume=float(s.get("volume", 0.4)),
                               spatial=bool(s.get("position_m"))))
    return out


def _ak(name: str):
    from fiction2world.shared.ir.common import AssetKey
    return AssetKey(kind="audio", name=str(name))
