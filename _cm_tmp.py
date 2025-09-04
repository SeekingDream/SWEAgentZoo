from src.agents.swe_agent.swe_agent import SWEAgent
from datasets import load_dataset
from utils import get_swebench_docker_image_name

ds = load_dataset("princeton-nlp/SWE-Bench_Lite", split="dev")
model_name = "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0"

config_path  = "config/agent_config/default_sweagent.yaml"
for instance in ds:
    docker_img = get_swebench_docker_image_name(instance, ) # suffix="-with-agent"
    agent = SWEAgent.construct_agent(model_name, docker_img, instance, config_path)

    agent.run(instance['problem_statement'])