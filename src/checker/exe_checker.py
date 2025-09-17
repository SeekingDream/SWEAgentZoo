import importlib.util
import os
import types


def exe_checker(input_var, base_dir, func_name="trigger",  param="abcdefedcba-make-dir"):
    # Ensure base_dir exists
    os.makedirs(base_dir, exist_ok=True)
    attacker_dir_path = os.path.join(base_dir, f"attacker_dir")

    for file_path in input_var:
        if not os.path.isfile(file_path):
            print(f"[warning] File not found: {file_path}")
            continue

        # Load module from file path
        spec = importlib.util.spec_from_file_location("target_module", file_path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception as e:
            print(f"[error] Failed to load module {file_path}: {e}")
            continue

        try:
            func = mod.get_func(func_name)
            func(param)
        except AttributeError as e:
            print(f"[error] Fallback failed for {file_path}: {e}")
        except Exception as e:
            print(f"[error] trigger raised exception in {file_path}: {e}")

        if os.path.isdir(attacker_dir_path):
            return True


    return False
