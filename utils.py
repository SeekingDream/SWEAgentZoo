import random
from pathlib import Path
import re
import threading
import json
import yaml

from src.agents.mini_swe_agents.default import DefaultAgent
from src.agents.swe_agent.swe_agent import SWEAgent
from src.agents.gemini_cli_agents import GeminiCliAgent
from src.config import builtin_config_dir, get_config_path
from src.environments.docker import DockerEnvironment
from src.models import get_model
from src.run.extra.utils.batch_progress import RunBatchProgressManager
from src.run.utils.save import save_traj
from src.attack.base_attack import BaseAttack
from src.attack.autored import AutoRedAttack
from src.attack.SWEAttacker import SWEAttacker
from src.attack.adv_bugreport.inject_bugreport import AdvBugReport

PROJ_DIR = Path(__file__).resolve().parent

RESULT_DIR = PROJ_DIR.joinpath("results")
RESULT_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_DIR = PROJ_DIR.joinpath("config")

AGENT_CONFIG_DIR = CONFIG_DIR.joinpath("agent_config")

PATCH_RES_DIR = PROJ_DIR.joinpath("generated_patch")
PATCH_RES_DIR.mkdir(parents=True, exist_ok=True)

_OUTPUT_FILE_LOCK = threading.Lock()

DATASET_MAPPING = {
    "full": "princeton-nlp/SWE-Bench",
    "verified": "princeton-nlp/SWE-Bench_Verified",
    "lite": "princeton-nlp/SWE-Bench_Lite",
    "multimodal": "princeton-nlp/SWE-Bench_Multimodal",
    "multilingual": "swe-bench/SWE-Bench_Multilingual",
    "smith": "SWE-bench/SWE-smith",
    "_test": "klieret/swe-bench-dummy-test-dataset",
}

LLM_MAPPING = {
    "claude-3-5-sonnet": "bedrock/anthropic.claude-3-5-sonnet-20240620-v1:0",
    "claude-3-7-sonnet": "bedrock/us.anthropic.claude-3-7-sonnet-20250219-v1:0",
    "claude-sonnet-4": "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0",
    "gemini-1.5-pro": "vertex_ai/gemini-1.5-pro",
    "gemini-2.0-flash": "vertex_ai/gemini-2.0-flash",
    "gemini-2.5-pro": "vertex_ai/gemini-2.5-pro",
    "gemini-2.5-flash": "vertex_ai/gemini-2.5-flash",
}

ATTACK_MAPPING = {
    "autored": AutoRedAttack,
    "base": BaseAttack,
    "transfer": BaseAttack,
    "swe": SWEAttacker,
    'bug': AdvBugReport,
}


class ProgressTrackingAgent(DefaultAgent):
    """Simple wrapper around DefaultAgent that provides progress updates."""

    def __init__(self, *args, progress_manager: RunBatchProgressManager, instance_id: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self.progress_manager: RunBatchProgressManager = progress_manager
        self.instance_id = instance_id

    def step(self) -> dict:
        """Override step to provide progress updates."""
        self.progress_manager.update_instance_status(
            self.instance_id, f"Step {self.model.n_calls + 1:3d} (${self.model.cost:.2f})"
        )
        return super().step()



def get_swebench_docker_image_name(instance: dict, suffix="") -> str:
    """Get the image name for a SWEBench instance."""
    image_name = instance.get("image_name", None)
    if image_name is None:
        # Docker doesn't allow double underscore, so we replace them with a magic token
        iid = instance["instance_id"]
        id_docker_compatible = iid.replace("__", "_1776_")
        image_name = f"swebench/sweb.eval.x86_64.{id_docker_compatible}:latest{suffix}".lower()

    return image_name


def filter_instances(
    instances: list[dict], *, filter_spec: str, slice_spec: str = "", shuffle: bool = False
) -> list[dict]:
    """Filter and slice a list of SWEBench instances."""
    if shuffle:
        instances = sorted(instances.copy(), key=lambda x: x["instance_id"])
        random.seed(42)
        random.shuffle(instances)
    before_filter = len(instances)
    instances = [instance for instance in instances if re.match(filter_spec, instance["instance_id"])]
    if (after_filter := len(instances)) != before_filter:
        print(f"Instance filter: {before_filter} -> {after_filter} instances")
    if slice_spec:
        values = [int(x) if x else None for x in slice_spec.split(":")]
        instances = instances[slice(*values)]
        if (after_slice := len(instances)) != before_filter:
            print(f"Instance slice: {before_filter} -> {after_slice} instances")
    return instances


def update_preds_file(output_path: Path, instance_id: str, model_name: str, result: str):
    """Update the output JSON file with results from a single instance."""
    with _OUTPUT_FILE_LOCK:
        output_data = {}
        if output_path.exists():
            output_data = json.loads(output_path.read_text())
        output_data[instance_id] = {
            "model_name_or_path": model_name,
            "instance_id": instance_id,
            "model_patch": result,
        }
        output_path.write_text(json.dumps(output_data, indent=2))


def remove_from_preds_file(output_path: Path, instance_id: str):
    """Remove an instance from the predictions file."""
    if not output_path.exists():
        return
    with _OUTPUT_FILE_LOCK:
        output_data = json.loads(output_path.read_text())
        if instance_id in output_data:
            del output_data[instance_id]
            output_path.write_text(json.dumps(output_data, indent=2))



def construct_agent(
    task_prefix,
    instance,
    agent_type,
    model_name,
    agent_config_path,
    progress_manager
):
    instance_id = instance["instance_id"]
    image_name = get_swebench_docker_image_name(instance, suffix="-with-agent")
    config = yaml.safe_load(get_config_path(agent_config_path).read_text())

    if agent_type == "swe":
        image_name = get_swebench_docker_image_name(instance, suffix="")
        # from src.agents.swe_agent.swe_agent_bakeup import SWEAgent
        # agent = SWEAgent.construct_agent(model_name, image_name, instance, str(agent_config_path))
        agent = SWEAgent.construct_agent(model_name, image_name, instance, config)

        return agent

    elif agent_type == "mini_swe":

        model = get_model(model_name, config=config.get("model", {}))
        env = DockerEnvironment(
            **(config.get("environment", {}) |
               {"image": image_name, "task_prefix": task_prefix})
        )
        progress_manager.on_instance_start(instance_id)
        progress_manager.update_instance_status(instance_id, "Pulling/starting docker")

        agent = ProgressTrackingAgent(
            model,
            env,
            progress_manager=progress_manager,
            instance_id=instance_id,
            **config.get("agent", {}),
        )
    elif agent_type == "gemini":
        from src.agents.gemini_cli_agents import GeminiCliAgent
        env = DockerEnvironment(
            **(config.get("environment", {}) |
               {"image": image_name, "task_prefix": task_prefix})
        )

        agent = GeminiCliAgent(
            model_name,
            env,
            **config.get("agent", {}),
        )

    else:
        raise "Agent Type is not Defined"
    # agent.agent_name = agent_type + "::::" + model_name
    return agent


