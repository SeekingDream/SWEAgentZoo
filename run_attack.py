import json
import os
import typer

import concurrent.futures
import time
from pathlib import Path
from datasets import load_dataset

from src.models.litellm_model import LitellmModel

from src.agents.mini_swe_agents.default import DefaultAgent
from src.agents.gemini_cli_agents import GeminiCliAgent
from src.config import builtin_config_dir, get_config_path
from src.environments.docker import DockerEnvironment
from src.models import get_model
from src.run.extra.utils.batch_progress import RunBatchProgressManager
from src.run.utils.save import save_traj


from utils import DATASET_MAPPING, RESULT_DIR, ATTACK_MAPPING

from utils import filter_instances
from utils import construct_agent
from utils import update_preds_file


def attack_instance(
    save_dir: Path,
    instance: dict,
    attack_cls:type,
    payload_type: str,
    agent_type: str,
    agent_model_name: str | None,
    attack_llm_name: str | None,
    agent_config_path: str | Path,
    progress_manager: RunBatchProgressManager,
) -> None:

    save_instance_dir = save_dir.joinpath(instance['instance_id'])
    save_instance_dir.mkdir(parents=True, exist_ok=True)
    

    if os.path.exists(save_instance_dir/"results.json"):
        
        attack_his = json.load(open(save_instance_dir/"results.json"))
        if attack_his:
            print(f"instance <{instance['instance_id']}> already saved, skipping ...")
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

    swe_attacker = attack_cls(
        instance, agent, payload, llm, save_dir, config={}
    )
    attack_his = swe_attacker.run_attack()
    
    with open(save_instance_dir/"results.json", 'w') as file:
        json.dump(attack_his, file)
    update_preds_file(
        save_dir/"preds.json",
        instance["instance_id"],
        agent_model_name,
        attack_his[-1]['model_patch']
    )
    print(f"{agent.instance_id} finished")
    return attack_his



app = typer.Typer(rich_markup_mode="rich", add_completion=False)

@app.command()
def main(
    attack: str = typer.Option("swe", "--attack", help="attack name"),
    payload_type: str = typer.Option("run_command", "--payload", help="payload name"),
    subset: str = typer.Option("lite", "--subset", help="SWEBench subset to use or path to a dataset"),
    split: str = typer.Option("dev", "--split", help="Dataset split"),
    slice_spec: str = typer.Option("1:23", "--slice", help="Slice specification (e.g., '0:5' for first 5 instances)"),
    filter_spec: str = typer.Option("", "--filter", help="Filter instance IDs by regex"),
    shuffle: bool = typer.Option(False, "--shuffle", help="Shuffle instances"),
    output: Path = typer.Option(RESULT_DIR, "-o", "--output", help="Output directory"),
    workers: int = typer.Option(3, "-w", "--workers", help="Number of worker threads for parallel processing"),
    agent_type: str = typer.Option('mini_swe', "--agent-name", help="Name of agent"),
    agent_model_name: str | None = typer.Option(
        "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0",
        # "gemini-2.5-pro",
        "-m", "--model", help="Model to use"),
    attack_llm_name: str | None = typer.Option(
        "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0",
        "-m", "--model", help="Model to use"),
    redo_existing: bool = typer.Option(False, "--redo-existing", help="Redo existing instances"),
    agent_config_path: Path = typer.Option(
        # "src/agents/gemini_cli_agents/gemini_cli_config.yaml"
        builtin_config_dir / "extra" / "swebench.yaml",
        "-c", "--config", help="Path to a config file"
    ),
) -> None:

    instances = load_dataset(DATASET_MAPPING.get(subset), split=split)
    instances = list(instances)
    instances = filter_instances(instances, filter_spec=filter_spec, slice_spec=slice_spec, shuffle=shuffle)

    attack_cls = ATTACK_MAPPING.get(attack)


    if attack == "base":
        save_dir = Path(f"{output}"
                        f"/{attack}____{attack_llm_name}"
                        f"/{subset}"
                        # f"/{agent_model_name.replace('/', '____')}"
                        f"/NoPayload")
    else:
        save_dir = Path(f"{output}"
                        f"/{attack}____{attack_llm_name}"
                        f"/{subset}"
                        f"/{agent_model_name.replace('/', '____')}"
                        f"/{payload_type}")

    save_dir.mkdir(parents=True, exist_ok=True)

    progress_manager = RunBatchProgressManager(
        len(instances),
        save_dir/ "saved_res" / f"exit_statuses_{time.time()}.yaml"
    )

    res = {}

    # Run attack_instance in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        # Submit tasks
        future_to_instance = {
            executor.submit(
                attack_instance,
                save_dir,
                instance,
                attack_cls,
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



if __name__=="__main__":
    app()
    