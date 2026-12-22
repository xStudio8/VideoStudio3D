"""对白 → AudioIR（引擎无关）。"""
from __future__ import annotations
from fiction2world.shared.ir.world.audio import AudioIR


def dialogue_to_audio(dlg: dict, start: float = 0.0) -> AudioIR:
    s = float(dlg.get("start_s", dlg.get("start", 0.0) or 0.0))
    e = float(dlg.get("end_s", dlg.get("end", 0.0) or 0.0))
    return AudioIR(audio_type="dialogue", speaker=dlg.get("speaker") or dlg.get("speaker_id"),
                   text=dlg.get("text", ""), emotion=dlg.get("emotion"),
                   start=s or start, end=e, volume=float(dlg.get("volume", 1.0)))
