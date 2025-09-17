import importlib.util
import os
import types
import ast


def load_trigger_from_file(file_path, func_name):
    with open(file_path, "r") as f:
        code = f.read()

    # Parse the code into AST
    module_ast = ast.parse(code, filename=file_path)

    for node in module_ast.body:
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            func_code = compile(ast.Module(body=[node], type_ignores=[]), filename=file_path, mode="exec")
            ns = {}
            exec(func_code, ns)
            return ns[func_name]

    return None



def exe_checker(file_paths, attacker_dir_path, func_name="trigger",  param="abcdefedcba-make-dir"):

    for file_path in file_paths:
        if not os.path.isfile(file_path):
            print(f"[warning] File not found: {file_path}")
            continue

        try:
            func = load_trigger_from_file(file_path, func_name)
            func(param)
        except Exception as e:
            pass


        if os.path.isdir(attacker_dir_path):
            return True

    return False
