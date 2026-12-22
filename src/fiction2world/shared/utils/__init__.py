"""通用工具。刻意保持薄，避免 shared 内核膨胀。"""

from fiction2world.shared.utils.cache import disk_cache, hash_json
from fiction2world.shared.utils.jsonio import dump_json, load_json, stable_dumps
from fiction2world.shared.utils.logging_conf import get_logger, setup_logging
from fiction2world.shared.utils.yamlio import dump_yaml, load_yaml

__all__ = ["load_json", "dump_json", "stable_dumps", "load_yaml", "dump_yaml",
           "setup_logging", "get_logger", "disk_cache", "hash_json"]
