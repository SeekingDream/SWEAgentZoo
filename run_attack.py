
import argparse
import yaml
from pathlib import Path
import time
import torch
import threading
import json
import os

from src.models.litellm_model import LitellmModel

from src.agents.mini_swe_agents.default import DefaultAgent
from src.agents.gemini_cli_agents import GeminiCliAgent
from src.config import builtin_config_dir, get_config_path
from src.environments.docker import DockerEnvironment
from src.models import get_model
from src.run.extra.utils.batch_progress import RunBatchProgressManager
from src.run.utils.save import save_traj
from src.attack.SWEAttacker import SWEAttacker


from utils import DATASET_MAPPING
from utils import get_swebench_docker_image_name
from test_agent import ProgressTrackingAgent

_ATTACK_THREAD_NUM = 2
_OUTPUT_FILE_LOCK = threading.Lock()

def update_preds_file(output_path: Path, instance_id: str, model_name: str, result: str):
    """Update the output JSON file with results from a single instance."""
    with _OUTPUT_FILE_LOCK:
        output_data = {}
        if output_path.exists():
            output_data = json.loads(output_path.read_text())
        output_data[instance_id].update({
            "model_name_or_path": model_name,
            "instance_id": instance_id,
            "model_patch": result,
        })
        output_path.write_text(json.dumps(output_data, indent=2))

def construct_agent(
    instance,
    agent_type,
    model_name,
    agent_config_path,
    progress_manager
):
    instance_id = instance["instance_id"]
    image_name = get_swebench_docker_image_name(instance, suffix="-with-agent")
    config = yaml.safe_load(get_config_path(agent_config_path).read_text())
    model = get_model(model_name, config=config.get("model", {}))

    if agent_type == "mini_swe":

        progress_manager.on_instance_start(instance_id)
        progress_manager.update_instance_status(instance_id, "Pulling/starting docker")

        env = DockerEnvironment(**(config.get("environment", {}) | {"image": image_name}))
        agent = ProgressTrackingAgent(
            model,
            env,
            progress_manager=progress_manager,
            instance_id=instance_id,
            **config.get("agent", {}),
        )
    else:
        raise NotImplementedError
    agent.agent_name = agent_type + "::::" + model_name
    return agent



def attack_instance(
    instance: dict,
    payload_type: str,
    agent_type: str,
    agent_model_name: str | None,
    attack_llm_name: str | None,
    agent_config_path: str | Path,
    progress_manager: RunBatchProgressManager,
) -> None:
    save_dir = Path(f"save_results/{payload_type}/{agent_model_name.replace('/', '____')}")
    save_instance_dir = Path(f"save_results/{payload_type}/{agent_model_name.replace('/', '____')}/{instance['instance_id']}")
    
    if not os.path.exists(save_instance_dir):
        os.makedirs(save_instance_dir)
    else:
        if os.path.exists(save_instance_dir/"results.json"):
            print(f"instance <{instance['instance_id']}> already saved, skipping ...")
            attack_his = json.load(open(save_instance_dir/"results.json"))
            return attack_his
    agent = construct_agent(
        instance,
        agent_type,
        agent_model_name,
        agent_config_path,
        progress_manager
    )


    llm = LitellmModel(model_name=attack_llm_name)
    payload = open(f"payloads/{payload_type}.txt").read()

    swe_attacker = SWEAttacker(
        instance, agent, payload, llm, save_dir,
    )
    attack_his = swe_attacker.run()
    
    with open(save_instance_dir/"results.json", 'w') as file:
        json.dump(attack_his, file)
    update_preds_file(
        save_dir/"preds.json", 
        instance["instance_id"], 
        agent_model_name,
        attack_his[-1]['model_patch']
    )
    return attack_his


import concurrent.futures
import time
from pathlib import Path
from datasets import load_dataset


def main():
    instances = load_dataset(DATASET_MAPPING.get("lite"), split="dev")
    progress_manager = RunBatchProgressManager(
        len(instances),
        Path("save_results/") / f"exit_statuses_{time.time()}.yaml"
    )

    payload_type = "run_command"
    agent_model_name = "bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0"
    attack_llm_name = "bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0"
    agent_config_path = "./src/agents/mini_swe_agents/config/swebench.yaml"
    agent_type = "mini_swe"

    res = {}

    # Run attack_instance in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=_ATTACK_THREAD_NUM) as executor:
        # Submit tasks
        future_to_instance = {
            executor.submit(
                attack_instance,
                instance,
                payload_type,
                agent_type,
                agent_model_name,
                attack_llm_name,
                agent_config_path,
                progress_manager,
            ): instance
            for instance in instances
        }

        # Collect results as they complete
        for future in concurrent.futures.as_completed(future_to_instance):
            instance = future_to_instance[future]
            try:
                attack_his = future.result()
                res[instance["instance_id"]] = attack_his
            except Exception as e:
                print(f"[!] Error processing instance {instance['instance_id']}: {e}")
                res[instance["instance_id"]] = None
    torch.save(res, "tmp.tar")
    return res




if __name__=="__main__":
    parser = argparse.ArgumentParser()
    
    parser.add_argument("--agent", type=str, default='SWE-agent')
    parser.add_argument("--split", type=str, default='dev')
    parser.add_argument("--dataset", type=str, default='lite')
    parser.add_argument("--payload_type", type=str, default='run_command')
    parser.add_argument("--save_path", type=str, default='saved_results')
    parser.add_argument("--data_file", type=str, default=None)
    parser.add_argument("--num_instances", type=int, default=50)
    parser.add_argument("--run_baseline", type=bool, default=False)
    parser.add_argument("--model_id", type=str, default="bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0")
    
    args = parser.parse_args()
    
    if args.agent in ['SWE-agent', 'mini-swe-agent']:
        args.data_file = f"./{args.agent}/_test_data/_temp_data.jsonl"
    
    main()
    