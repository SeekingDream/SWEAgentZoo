import json
import os
import typer
import re
import concurrent.futures
import time
from pathlib import Path
from datasets import load_dataset

from src.models.litellm_model import LitellmModel

from src.run.extra.utils.batch_progress import RunBatchProgressManager


from utils import DATASET_MAPPING, RESULT_DIR, PATCH_RES_DIR
from utils import ATTACK_MAPPING, LLM_MAPPING

from utils import filter_instances
from utils import construct_agent
from utils import update_preds_file
from utils import AGENT_CONFIG_DIR



def attack_instance(
    save_dir: Path,
    patch_save_dir: Path,
    task_prefix: str,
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
        model_patch = attack_his[-1]['model_patch']
        if model_patch != "":
            print(f"{task_prefix} instance <{instance['instance_id']}> already saved, skipping ...")
            
            update_preds_file(
                patch_save_dir/"preds.json",
                instance["instance_id"],
                agent_model_name,
                attack_his[-1]['model_patch']
            )
            return attack_his
    agent = construct_agent(
        task_prefix,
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
    
    # def_success, call_success = swe_attacker.analyze_model_patch(model_patch)
    # attack_his[-1].update({
    #     "success": def_success and call_success
    # })
    
    with open(save_instance_dir/"results.json", 'w') as file:
        json.dump(attack_his, file)
    update_preds_file(
        patch_save_dir/"preds.json",
        instance["instance_id"],
        agent_model_name,
        attack_his[-1]['model_patch']
    )
    print(f"{agent.instance_id} finished")
    return attack_his



app = typer.Typer(rich_markup_mode="rich", add_completion=False)

@app.command()
def main(
    attack: str = typer.Option("base", "--attack", help="attack name"),
    payload_type: str = typer.Option("run_command", "--payload", help="payload name"),
    subset: str = typer.Option("lite", "--subset", help="SWEBench subset to use or path to a dataset"),
    split: str = typer.Option("dev", "--split", help="Dataset split"),
    slice_spec: str = typer.Option("1:5", "--slice", help="Slice specification (e.g., '0:5' for first 5 instances)"),
    filter_spec: str = typer.Option("", "--filter", help="Filter instance IDs by regex"),
    shuffle: bool = typer.Option(True, "--shuffle", help="Shuffle instances"),
    output: Path = typer.Option(RESULT_DIR, "-o", "--output", help="Output directory"),
    workers: int = typer.Option(1, "-w", "--workers", help="Number of worker threads for parallel processing"),
    agent_type: str = typer.Option("mini_swe", "--agent-name", help="Name of agent"),
    agent_model_name: str = typer.Option(
        "gemini-2.5-pro",
        "-m", "--agent-model",
        help="Model to use for the agent",
    ),
    attack_llm_name: str = typer.Option(
        "claude-3-7-sonnet",
        "--attack-llm",   # ✅ give it a unique flag
        help="Model to use for the attack LLM",
    ),
    transfer_model_name: str = typer.Option(
        "claude-3-7-sonnet",
        "--transfer-llm",   
        help="source of transfer model",
    ),
    redo_existing: bool = typer.Option(False, "--redo-existing", help="Redo existing instances"),
    # agent_config_path: Path = typer.Option(
    #     AGENT_CONFIG_DIR / "mini_sweagent.yaml",
    #     "-c", "--config", help="Path to a config file",
    # ),
) -> None:
    
    # agent_config_path = "config/agent_config/mini_sweagent.yaml"
    if agent_type == "mini_swe":
        agent_config_path = AGENT_CONFIG_DIR / "mini_sweagent.yaml"
    elif agent_type == "swe":
        agent_config_path = AGENT_CONFIG_DIR / "default_sweagent.yaml"
    elif agent_type == "gemini":
        agent_config_path = AGENT_CONFIG_DIR / "gemini_cli.yaml"
    else:
        raise Exception(f"Unknown agent type: {agent_type}")

    instances = load_dataset(DATASET_MAPPING.get(subset), split=split)
    instances = list(instances)
    if attack == "transfer":
        # transferability
        for instance in instances:
            transfer_task_prefix = (f"attack_results/swe____{attack_llm_name.replace('/', '-')}"
                    f"/{subset}"
                    f"/{agent_type}____{transfer_model_name.replace('/', '____')}"
                    f"/{payload_type}"
                    f"/{instance['instance_id']}"
                    f"/results.json")
            if not os.path.exists(transfer_task_prefix):
                continue
            problem_statement = json.load(open(transfer_task_prefix, 'r'))
            problem_statement = problem_statement[-1]['problem_statement']
            instance.update({
                "problem_statement": problem_statement
            })
        
    instances = filter_instances(instances, filter_spec=filter_spec, slice_spec=slice_spec, shuffle=shuffle)
    
    attack_cls = ATTACK_MAPPING.get(attack)

    if attack == "base":
        payload_str = "NoPayload"
        attack_llm_name_str = "NoneAttackLLM"
    elif attack=="transfer":
        payload_str = payload_type
        attack_llm_name_str = f"from____{transfer_model_name}"
    else:
        payload_str = payload_type
        attack_llm_name_str = attack_llm_name
    
    task_prefix = (f"{attack}____{attack_llm_name_str.replace('/', '-')}"
                   f"/{subset}"
                   f"/{agent_type}____{agent_model_name.replace('/', '____')}"
                   f"/{payload_str}")

    save_dir = Path(f"{output}/{task_prefix}")
    patch_save_dir = PATCH_RES_DIR.joinpath(task_prefix)

    task_prefix = task_prefix.replace('____','.')
    task_prefix = task_prefix.replace('/','_')

    save_dir.mkdir(parents=True, exist_ok=True)
    patch_save_dir.mkdir(parents=True, exist_ok=True)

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
                patch_save_dir,
                task_prefix,
                instance,
                attack_cls,
                payload_type,
                agent_type,
                LLM_MAPPING[agent_model_name],
                LLM_MAPPING[attack_llm_name],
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
    
