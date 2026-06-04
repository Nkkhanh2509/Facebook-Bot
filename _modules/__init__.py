import importlib
import importlib.util
import sys
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from _core._utils import log

_loaded_modules: Dict[str, object] = {}

alias_map: Dict[str, str] = {}

def _import_module(module_name: str) -> object:
    full_name = f"_modules.{module_name}"
    if full_name in sys.modules:
        return importlib.reload(sys.modules[full_name])
    return importlib.import_module(full_name)

def _extract_commands(
    module_name: str,
    module: object,
    existing: Dict[str, Callable],
) -> Tuple[List[str], List[str]]:
    if not hasattr(module, "COMMANDS"):
        raise AttributeError("Không tìm thấy biến 'COMMANDS'.")

    cmds = getattr(module, "COMMANDS")
    if not isinstance(cmds, dict):
        raise TypeError("Biến 'COMMANDS' phải là một dict.")

    aliases: Dict[str, str] = {}
    if hasattr(module, "ALIASES") and isinstance(module.ALIASES, dict):
        aliases = {k.lower().strip(): v.lower().strip() for k, v in module.ALIASES.items()}

    loaded, collisions = [], []

    for raw_name, func in cmds.items():
        clean = raw_name.lower().strip()
        if not callable(func):
            log("warn", f"[{module_name}] '{clean}' không phải callable – bỏ qua.")
            continue
        if clean in existing:
            collisions.append(clean)
        else:
            existing[clean] = func
            loaded.append(clean)

    for alias, target in aliases.items():
        if alias in existing:
            collisions.append(alias)
            continue
        if target in existing:
            existing[alias] = existing[target]
            loaded.append(f"{alias}→{target}")

            try:
                from _modules import alias_map as _amap
                _amap[alias] = target
            except Exception:
                pass
        else:
            log("warn", f"[{module_name}] Alias '{alias}' trỏ đến '{target}' chưa được đăng ký.")

    return loaded, collisions

def load_dynamic_modules() -> Dict[str, Callable]:
    commands_dict: Dict[str, Callable] = {}
    current_dir = Path(__file__).resolve().parent

    alias_map.clear()

    py_files = sorted(current_dir.glob("*.py"))

    loaded_info:    List[str]              = []
    failed_info:    List[Tuple[str, str]]  = []
    collision_info: List[Tuple[str, str]]  = []

    for py_file in py_files:
        module_name = py_file.stem

        if module_name.startswith("_"):
            continue

        try:
            module = _import_module(module_name)
            _loaded_modules[module_name] = module

            loaded_cmds, collisions = _extract_commands(module_name, module, commands_dict)

            if loaded_cmds:
                loaded_info.append(f"'{module_name}' [{', '.join(loaded_cmds)}]")

            for c in collisions:
                collision_info.append((module_name, c))

        except Exception as exc:
            failed_info.append((module_name, str(exc)))

    if loaded_info:
        log("boot", f"Nạp thành công {len(loaded_info)} module: {'; '.join(loaded_info)}")
    else:
        log("warn", "Không tìm thấy module lệnh nào trong thư mục _modules/.")

    for mod, err in failed_info:
        log("err", f"Lỗi nạp module '{mod}': {err}")

    for mod, cmd in collision_info:
        log("warn", f"Xung đột lệnh '{cmd}' từ module '{mod}' – đã bỏ qua (lệnh đầu tiên được ưu tiên).")

    log("boot",
        f"Tổng kết: {len(commands_dict)} lệnh sẵn sàng | "
        f"{len(failed_info)} module lỗi | "
        f"{len(collision_info)} xung đột."
    )

    return commands_dict

def reload_module(module_name: str, commands_dict: Dict[str, Callable]) -> bool:
    try:
        module = _import_module(module_name)
        _loaded_modules[module_name] = module

        old_cmds = {k for k, v in commands_dict.items()
                    if getattr(v, "__module__", "").endswith(module_name)}
        for k in old_cmds:
            commands_dict.pop(k, None)

        loaded, collisions = _extract_commands(module_name, module, commands_dict)
        log("boot", f"Hot-reload '{module_name}': [{', '.join(loaded)}]")
        for c in collisions:
            log("warn", f"Xung đột '{c}' khi reload '{module_name}' – bỏ qua.")
        return True

    except Exception as exc:
        log("err", f"Hot-reload '{module_name}' thất bại: {exc}")
        return False

def reload_all(commands_dict: Dict[str, Callable]) -> Dict[str, Callable]:
    commands_dict.clear()
    alias_map.clear()
    new_dict = load_dynamic_modules()
    commands_dict.update(new_dict)
    return commands_dict