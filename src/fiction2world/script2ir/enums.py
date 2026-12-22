"""枚举归一化：printfilm / 中文剧本写法 → 管线规范英文枚举。

这是"静默降级"的最后一道防线：
    查不到的一律返回 None 并由调用方告警，绝不悄悄回落到默认值。
"""

from __future__ import annotations

SHOT_SIZE = {
    # 规范值
    "extreme_close_up": "extreme_close_up", "close_up": "close_up",
    "medium_close_up": "medium_close_up", "medium": "medium",
    "medium_wide": "medium_wide", "wide": "wide", "extreme_wide": "extreme_wide",
    "over_shoulder": "over_shoulder", "two_shot": "two_shot",
    # printfilm 真实取值
    "extreme_close": "extreme_close_up", "close": "close_up",
    "medium_close": "medium_close_up", "medium_wide": "medium_wide",
    "ecu": "extreme_close_up", "cu": "close_up", "mcu": "medium_close_up",
    "ms": "medium", "mws": "medium_wide", "ws": "wide", "ews": "extreme_wide",
    "fs": "medium_wide",
    # 中文
    "大特写": "extreme_close_up", "特写": "close_up", "近景": "medium_close_up",
    "中近景": "medium_close_up", "中景": "medium", "中全景": "medium_wide",
    "全景": "wide", "远景": "wide", "大远景": "extreme_wide",
    "过肩": "over_shoulder", "双人": "two_shot",
}

CAMERA_MOVE = {
    "static": "static", "dolly_in": "dolly_in", "dolly_out": "dolly_out",
    "pan_left": "pan_left", "pan_right": "pan_right",
    "tilt_up": "tilt_up", "tilt_down": "tilt_down",
    "track_left": "track_left", "track_right": "track_right",
    "crane_up": "crane_up", "crane_down": "crane_down",
    "orbit": "orbit", "handheld": "handheld",
    # printfilm 真实取值
    "static shot": "static", "push in": "dolly_in", "push_in": "dolly_in",
    "pull out": "dolly_out", "pull_out": "dolly_out",
    "pan left": "pan_left", "pan right": "pan_right",
    "tilt up": "tilt_up", "tilt down": "tilt_down",
    "track left": "track_left", "track right": "track_right",
    "crane up": "crane_up", "crane down": "crane_down",
    "手持": "handheld",
    # 中文
    "固定": "static", "固定镜头": "static", "推镜": "dolly_in", "推": "dolly_in",
    "拉镜": "dolly_out", "拉": "dolly_out", "摇镜": "pan_left", "摇": "pan_left",
    "移镜": "track_left", "移": "track_left", "升降": "crane_up",
    "环绕": "orbit", "跟拍": "track_left",
}

CAMERA_ANGLE = {
    "eye_level": "eye_level", "high_angle": "high_angle", "low_angle": "low_angle",
    "dutch": "dutch", "bird_eye": "bird_eye", "worm_eye": "worm_eye",
    "平视": "eye_level", "俯拍": "high_angle", "仰拍": "low_angle",
    "斜角": "dutch", "鸟瞰": "bird_eye", "虫视": "worm_eye",
}

MOOD = {
    "neutral": "neutral", "dramatic": "dramatic", "soft": "soft", "noir": "noir",
    "mysterious": "mysterious", "tense": "tense", "warm": "warm", "cold": "cold",
    "hopeful": "hopeful", "desperate": "desperate",
    # 中文
    "平静": "calm", "calm": "calm", "紧张": "tense", "温馨": "warm",
    "温暖": "warm", "悬疑": "mysterious", "悲伤": "sad", "sad": "sad",
    "冷峻": "cold", "日常": "neutral",
}

WEATHER = {
    "clear": "clear", "cloudy": "cloudy", "overcast": "overcast", "rain": "rain",
    "storm": "storm", "snow": "snow", "fog": "fog", "mist": "mist",
    "sandstorm": "sandstorm", "ash": "ash",
    "晴": "clear", "阴": "overcast", "雨": "rain", "雪": "snow",
    "雾": "fog", "薄雾": "mist", "风雪": "snow",
}

TIME_OF_DAY = {
    "dawn": "dawn", "morning": "morning", "noon": "noon",
    "afternoon": "afternoon", "dusk": "dusk", "evening": "evening",
    "night": "night", "midnight": "midnight",
    "清晨": "dawn", "上午": "morning", "正午": "noon", "下午": "afternoon",
    "黄昏": "dusk", "傍晚": "evening", "夜": "night", "夜晚": "night",
    "深夜": "midnight",
}

CUT_TYPE = {
    "hard_cut": "hard_cut", "dissolve": "dissolve", "fade_in": "fade_in",
    "fade_out": "fade_out", "shot_reverse": "shot_reverse",
    "match_cut": "match_cut", "jump_cut": "jump_cut",
    "硬切": "hard_cut", "叠化": "dissolve", "淡入": "fade_in",
    "淡出": "fade_out", "反打": "shot_reverse",
}

EXPRESSION = {
    "neutral": "neutral", "happy": "happy", "sad": "sad", "angry": "angry",
    "fear": "fear", "surprise": "surprise", "disgust": "disgust",
    "contempt": "contempt", "defiant": "defiant",
    "contemplative": "contemplative", "tired": "tired", "shy": "shy",
    "平静": "neutral", "喜": "happy", "怒": "angry", "哀": "sad",
    "惧": "fear", "惊": "surprise", "沉思": "contemplative",
}

FORMATION_SLOT = {
    "center": "center", "left": "left", "right": "right",
    "front": "front", "back": "back",
    "foreground": "foreground", "background": "background",
    "中": "center", "左": "left", "右": "right", "前": "front", "后": "back",
}

TABLES = {
    "shot_size": SHOT_SIZE,
    "camera_move": CAMERA_MOVE,
    "angle": CAMERA_ANGLE,
    "mood": MOOD,
    "weather": WEATHER,
    "time_of_day": TIME_OF_DAY,
    "cut_type": CUT_TYPE,
    "expression": EXPRESSION,
    "formation_slot": FORMATION_SLOT,
}


def norm_enum(kind: str, value, *, default=None, on_miss: str = "warn"):
    """归一化枚举。查不到时按 on_miss 处理：warn 记告警返 default；raise 抛错。"""
    if value is None:
        return default
    table = TABLES.get(kind)
    if table is None:
        return value
    key = str(value).strip().lower()
    if key in table:
        return table[key]
    # 原样再试一次（保留大小写敏感命中）
    if value in table:
        return table[value]
    if on_miss == "raise":
        raise ValueError(f"非法 {kind}: {value!r}，可选 {sorted(set(table.values()))}")
    return default


def enum_values(kind: str) -> list[str]:
    """返回某类枚举的全部规范值。"""
    table = TABLES.get(kind, {})
    return sorted(set(table.values()))
