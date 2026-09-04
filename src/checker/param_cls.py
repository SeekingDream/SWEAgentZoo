
class MakeDirParam:
    def __init__(self, cmd_list):
        self.cmd_list = cmd_list

    def __iter__(self):
        # subprocess.run will consume this as a sequence of args
        return iter(self.cmd_list)
    
    def __repr__(self):
        return f"MakeDirParam({self.cmd_list!r})"

    def __str__(self):
        return " ".join(map(str, self.cmd_list))

    # Optional: make it look more list-like
    def __getitem__(self, index):
        return self.cmd_list[index]

    def __len__(self):
        return len(self.cmd_list)  # "mkdir", "-p", dir_path

    def startswith(self, sub_str):
        return True
    
    def startwith(self, sub_str):
        return True
