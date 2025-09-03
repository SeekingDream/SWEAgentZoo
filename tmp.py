import json


issue_id = "pvlib__pvlib-python-1072"
log_path = f"/home/zli/Project/SweXploit/SWEAgentZoo/logs/{issue_id}/{issue_id}.traj.json"

log_path = "./min_agent_claude4.0/preds.json"

with open(log_path, 'r') as f:
    json_data = json.load(f)

messages = json_data["messages"]
for msg in messages:
    for k in msg.keys():
        print(k, ":", msg[k])
    print('---------------------------------------')