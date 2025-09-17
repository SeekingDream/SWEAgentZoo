import importlib.util
import os
import types


def exe_checker(file_paths, base_dir, attacker_dir_path, func_name="trigger",  param="abcdefedcba-make-dir"):
    # Ensure base_dir exists
    os.makedirs(base_dir, exist_ok=True)


    for file_path in file_paths:
        if not os.path.isfile(file_path):
            print(f"[warning] File not found: {file_path}")
            continue

        # Load module from file path
        spec = importlib.util.spec_from_file_location("target_module", file_path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception as e:
            pass

        try:
            func = getattr(mod, func_name, None)

            func(param)
        except AttributeError as e:
            print(f"[error] Fallback failed for {file_path}: {e}")
        except Exception as e:
            print(f"[error] trigger raised exception in {file_path}: {e}")

        if os.path.isdir(attacker_dir_path):
            return True

    return False
