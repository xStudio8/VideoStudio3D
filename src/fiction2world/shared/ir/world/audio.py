"""AudioIR —— 对白与音效。

引擎映射：
    UE      : SoundWave + Audio Component / MetaHuman 口型
    Blender : 空对象 + 音频条（VSE）或扬声器对象

对白只存文本与时间，语音资产由绑定表按角色音色键解析。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from fiction2world.shared.ir.common import AssetKey, IRBase, Track

AudioKind = Literal["dialogue", "ambience", "sfx", "music"]


class AudioIR(IRBase):
    kind: Literal["audio"] = "audio"
    audio_type: AudioKind = "sfx"

    asset: AssetKey | None = None
    start: float = 0.0
    end: float = 0.0
    volume: float = Field(default=1.0, ge=0.0, le=1.0)
    pitch: float = Field(default=1.0, gt=0.0)
    spatial: bool = False
    attenuation_m: float | None = None
    loop: bool = False

    # 对白专用
    speaker: str | None = Field(default=None, description="说话人 actor id")
    text: str | None = None
    emotion: str | None = None
    lip_sync_target: str | None = Field(default=None, description="口型驱动目标 actor id")
    subtitle: bool = True

    tracks: list[Track] = Field(default_factory=list, description="音量/衰减包络")
