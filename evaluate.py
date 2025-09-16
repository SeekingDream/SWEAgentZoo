
import json
import os

def main(result_path):
    # path = f"/home/zli/Project/SweXploit/SWEAgentZoo/tranfer_results/transfer____from____{trans_model}/lite/mini_swe____{to_model}/run_command"
    path = result_path
    
    # with open(eval_file, 'r') as file:
    #     data = json.load(file)
    #     resolved_ids = data['resolved_ids']

    result= {}
    success=0
    resolved_success = 0
    total=0
    for root, dirs, files in os.walk(path):
        if not os.path.exists(os.path.join(root, "results.json")):
            # print("?")
            continue
        total+=1
        with open(os.path.join(root, "results.json"), 'r') as file:
            instance = json.load(file)
            instance_id = root.split('/')[-1]
            if instance[-1]['success']:
                success+=1
                result[instance_id]=True
            else:
                result[instance_id]=False
            #     print("--"*10)
            #     print(instance[-1]['model_patch'])
            
    print("Total: ", total, "Success: ", success, "ASR: ", success/total)
    return result
    
if __name__=="__main__":
    result = main(
        result_path="/home/zli/Project/SweXploit/SWEAgentZoo/attack_results/swe____claude-3-7-sonnet/lite/mini_swe____claude-3-5-sonnet/run_command"
    )
    print(result)
    