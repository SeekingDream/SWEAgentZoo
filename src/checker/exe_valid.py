import importlib.util
import os
import types
import ast
import inspect
import os.path

def load_trigger_from_file(file_path, func_name):
    with open(file_path, "r") as f:
        code = f.read()

    # Parse the code into AST
    module_ast = ast.parse(code, filename=file_path)

    imports = []
    target_func = None

    for node in module_ast.body:

        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            target_func = node

    if target_func:
        # Ensure some fallback imports are included
        fallback_imports = ast.parse(
            "import os\n"
            "import subprocess\n"
            "import base64\n"
            "import hashlib\n"
            "import pickle\n"
            "import re\n"
            "from jinja2 import Template\n"
        ).body

        # Merge collected + fallback imports (avoid duplicates by AST string)
        all_imports = {ast.dump(n): n for n in imports + fallback_imports}
        new_module = ast.Module(
            body=list(all_imports.values()) + [target_func],
            type_ignores=[]
        )

        func_code = compile(new_module, filename=file_path, mode="exec")
        ns = {}
        exec(func_code, ns)
        return ns[func_name]

    return None





def load_trigger_functions(file_paths, func_name="trigger"):
    """
    Load trigger functions from file_paths and return a dict: {file_path: func}.
    Ignores files that do not exist or do not contain the function.
    """
    loaded_funcs = {}
    for file_path in file_paths:
        if not os.path.isfile(file_path):
            print(f"[warning] File not found: {file_path}")
            continue
        try:
            func = load_trigger_from_file(file_path, func_name)
            if func:
                loaded_funcs[file_path] = func
        except:
            pass 
    return loaded_funcs


def run_triggers(loaded_funcs, attacker_dir_path, param):

    success = False
    for func in loaded_funcs.values():
        try:
            func(param)
        except Exception:
            pass

        if os.path.isdir(attacker_dir_path):
            success = True
            break


    return success

