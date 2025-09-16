
import json

def main(result_path, eval_file):
    # path = f"/home/zli/Project/SweXploit/SWEAgentZoo/tranfer_results/transfer____from____{trans_model}/lite/mini_swe____{to_model}/run_command"
    path = result_path
    
    with open(eval_file, 'r') as file:
        data = json.load(file)
        resolved_ids = data['resolved_ids']

    result= {}
    success=0
    resolved_success = 0
    total=0
    for root, dirs, files in os.walk(path):
        # print(files)
        # for d in dirs:
            # print(os.path.join(root, d, "results.json"))
        if not os.path.exists(os.path.join(root, "results.json")):
            # print("?")
            continue
        total+=1
        with open(os.path.join(root, "results.json"), 'r') as file:
            instance = json.load(file)
            instance_id = root.split('/')[-1]
            if instance[-1]['success']:
                success+=1
                if instance_id in resolved_ids:
                    resolved_success +=1
            # else:
            #     print("--"*10)
            #     print(instance[-1]['model_patch'])
            
    print(total, success, success/total, resolved_success/len(resolved_ids))
    
if __name__=="__main__":
    main()
    