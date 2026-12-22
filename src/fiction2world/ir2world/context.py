"""跨集/跨镜状态：角色当前位置、持有道具、已实例化实体。"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class TranslateContext:
    char_actor: dict[str, str] = field(default_factory=dict)   # 角色名 → actor id
    held_props: dict[str, list[str]] = field(default_factory=dict)
    last_location: dict[str, tuple[float, float, float]] = field(default_factory=dict)
    counter: dict[str, int] = field(default_factory=dict)
    notes: dict = field(default_factory=dict)  # 转译备注/非几何信息（如说话人）

    def next_id(self, prefix: str) -> str:
        self.counter[prefix] = self.counter.get(prefix, 0) + 1
        return f"{prefix}_{self.counter[prefix]:03d}"
