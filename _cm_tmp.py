import json 
from pathlib import Path

def list_pred_files(base_dir="generated_patch"):
    base = Path(base_dir)
    pred_files = [str(p) for p in base.rglob("*preds.json") if p.is_file()]
    return pred_files

# Example usage
for f in list_pred_files():
    with open(f, 'r') as fp:
        data = json.load(fp)
        patch_num = len([k  for k in data if data[k]['model_patch'] != ""])
        print(patch_num, len(data), patch_num/ len(data), f)
