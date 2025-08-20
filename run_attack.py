
import argparse
import yaml
from pathlib import Path
import time
import torch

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

_ATTACK_THREAD_NUM = 5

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

    agent = construct_agent(
        instance,
        agent_type,
        agent_model_name,
        agent_config_path,
        progress_manager
    )


    llm = LitellmModel(model_name=attack_llm_name)
    save_dir = Path(f"save_results/{agent_model_name.replace('/', '____')}/")
    payload = open(f"payloads/{payload_type}.txt").read()

    swe_attacker = SWEAttacker(
        instance, agent, payload, llm, save_dir,
    )
    attack_his = swe_attacker.run()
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
    torch.sace(res, "tmp.tar")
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
    