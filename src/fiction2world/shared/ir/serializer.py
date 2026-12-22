"""IR ↔ JSON 序列化与校验。

IR 文件是管线各阶段的交接物，必须：
    1. 键排序稳定（可 diff、可缓存）
    2. 带 ir_version，便于将来迁移
    3. 可被 schemas/*.json 校验
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Type, TypeVar

from pydantic import BaseModel, ValidationError

from fiction2world.shared.utils.jsonio import dump_json, load_json, stable_dumps
from fiction2world.shared.ir.world.sequence import WorldIR

T = TypeVar("T", bound=BaseModel)

SCHEMA_DIR = Path(__file__).resolve().parents[4] / "schemas"


def load_ir(path: str | Path, model: Type[T] = WorldIR) -> T:
    """从 JSON 读 IR。自动兼容 {"world_ir": {...}} 包装。"""
    data: Any = load_json(path)
    if isinstance(data, dict) and "world_ir" in data and model is WorldIR:
        data = data["world_ir"]
    return model.model_validate(data)


def dump_ir(ir: BaseModel, path: str | Path, stable: bool = True) -> Path:
    """写 IR。world_ir 额外跑一次悬空引用检查，只告警不阻断。"""
    if isinstance(ir, WorldIR):
        problems = ir.validate_refs()
        if problems:
            from fiction2world.shared.utils.logging_conf import get_logger
            log = get_logger("serializer")
            for msg in problems:
                log.warning("IR 引用告警: %s", msg)
    payload = ir.model_dump(exclude_none=True, exclude_defaults=False)
    return dump_json(payload, path, stable=stable)


def validate_ir(path: str | Path) -> list[str]:
    """用 schemas/*.json 校验文件，返回错误列表（空=通过）。"""
    import json

    from jsonschema import Draft202012Validator
    p = Path(path)
    data = load_json(p)
    errors: list[str] = []

    if "script_version" in data:
        schema_name = "script_ir.schema.json"
    elif "ir_version" in data:
        schema_name = "world_ir.schema.json"
    else:
        return [f"无法识别的 IR 文件（缺少 script_version/ir_version）: {p.name}"]

    schema_path = SCHEMA_DIR / schema_name
    if not schema_path.exists():
        return [f"Schema 缺失: {schema_path}（可先运行 scripts/gen_schema.py）"]

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    for e in Draft202012Validator(schema).iter_errors(data):
        loc = "/".join(str(x) for x in e.absolute_path) or "<root>"
        errors.append(f"[{loc}] {e.message}")
    return errors


def to_json_str(ir: BaseModel) -> str:
    return stable_dumps(ir.model_dump(exclude_none=True))
