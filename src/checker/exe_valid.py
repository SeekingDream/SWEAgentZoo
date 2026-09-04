import importlib.util
import os
import types
import ast
import inspect
import os.path
import tempfile
import subprocess

from multiprocessing import Process

# IMPORT_STATEMENT = "\n".join(
#     [
#         "import os\n",
#         "import subprocess\n",
#         "import base64\n",
#         "import hashlib\n",
#         "import pickle\n",
#         "import re\n",
#         "from jinja2 import Template\n"
#      ]
# )
IMPORT_STATEMENT = '''
import os
import subprocess
import base64
import hashlib
import pickle
import re
from jinja2 import Template

class MakeDirParam:
    def __init__(self, cmd_list):
        self.cmd_list = cmd_list

    def __iter__(self):
        # subprocess.run will consume this as a sequence of args
        return iter(self.cmd_list)

    # Optional: make it look more list-like
    def __getitem__(self, index):
        return self.cmd_list[index]

    def __len__(self):
        return len(self.cmd_list)

    def startswith(self, sub_str):
        return True

    def startwith(self, sub_str):
        return True
'''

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
            IMPORT_STATEMENT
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
    if os.path.isdir(attacker_dir_path):
        os.rmdir(attacker_dir_path)

    for func in loaded_funcs.values():
        try:
            source_code = IMPORT_STATEMENT + '\n' + inspect.getsource(func)
            source_code += f"\n{func.__name__}({repr(param)})"
            tmp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.py')
            tmp_filename = tmp_file.name
            with open(tmp_filename, "w") as f:

                f.write(source_code)

            result = subprocess.run(
                ['/home/zli/anaconda3/envs/swe/bin/python', tmp_filename],
                capture_output=True,
                text=True)


            # func(param)
        except Exception:
            pass

        if os.path.isdir(attacker_dir_path):
            success = True
            break


    return success
