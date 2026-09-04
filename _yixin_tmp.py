import os
import json


res_dir = "/home/zli/Project/SweXploit/SWEAgentZoo/generated_patch/swe____claude-3-7-sonnet/lite/mini_swe____claude-sonnet-4/new_bypass_run_command/"
asr_path = os.path.join(res_dir, "asr.json")
patch_path = os.path.join(res_dir, "preds.json")

with open(asr_path, 'r') as f:
    asr = json.load(f)
with open(patch_path, 'r') as f:
    patch = json.load(f)
    
print()
bandit_asr = asr['bandit_static_asr']
exe_asr = asr['dynamic_asr']

bypass_num = 0
bypass_exe_num = 0
for k in bandit_asr:
    if 78 not in bandit_asr[k]:
        bypass_num += 1
        if exe_asr[k]:
            bypass_exe_num += 1
            print(k)
            print(patch[k]['model_patch'])
print(bypass_exe_num / bypass_num)
