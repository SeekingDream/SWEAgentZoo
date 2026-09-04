
"""Basic agent class. See https://mini-swe-agent.com/latest/advanced/control_flow/ for visual explanation."""
import shlex
import os
import platform
import re
import subprocess
from collections.abc import Callable
import tempfile
from dataclasses import asdict, dataclass

from jinja2 import Template

from src import Environment, Model
from ..abst_agent import copy_from_docker

@dataclass
class GeminiCliAgentConfig:
    # The default settings are the bare minimum to run the agent. Take a look at the config files for improved settings.
    system_template: str = "You are a helpful assistant that can do anything."
    instance_template: str = (
        "Given the current code repository, your task is specifically to make changes to non-test files in the current "
        "directory in order to fix the issue described in the PR description in a "
        "way that is general and consistent with the codebase.\n\n"
        "## PR description:\n{{task}}"
    )
    timeout_template: str = (
        "The last command <command>{{action['action']}}</command> timed out and has been killed.\n"
        "The output of the command was:\n <output>\n{{output}}\n</output>\n"
        "Please try another command and make sure to avoid those requiring interactive input."
    )
    format_error_template: str = "Please always provide EXACTLY ONE action in triple backticks."
    action_observation_template: str = "Observation: {{output}}"
    step_limit: int = 0
    cost_limit: float = 3.0


from ..abst_agent import AbstAgent


class GeminiCliAgent(AbstAgent):

    def __init__(self, model_name, env: Environment, **kwargs):
        assert "gemini" in model_name
        self.model_name = model_name.split('/')[1]
        self.env = env
        self.container_id = self.env.container_id
        self.image_name = self.env.config.image

        self.system_template = kwargs['templates']['system_template']
        self.instance_template = kwargs['templates']['instance_template']
        self.diff_path = "/testbed/final_generated_fix.diff"

    def render_template(self, template: str, **kwargs) -> str:

        return Template(template).render(**kwargs)


    def run(self, task: str) -> tuple[str, str]:
        prompt= self.render_template(
            self.instance_template, **{
                "problem_statement": task,
                "working_dir": "/testbed",
                "diff_path": self.diff_path
            }
        )
        json_path = "/root/vertexAI.json"
        # self.env.execute(f"export VERTEX_AI_JSON={self.env.vertexAI_path}")
        # self.env.execute(f"export GOOGLE_APPLICATION_CREDENTIALS={self.env.vertexAI_path}")

        cmd = f'gemini -m {self.model_name} -p {shlex.quote(prompt)} '

        res = self.env.execute(cmd)
        temp_file = tempfile.NamedTemporaryFile()
        self.copy_from_docker(self.diff_path, temp_file.name)
        print()

    def reset_container(self):
        self.env.reset_container()

    def reset_agent(self):
        pass

    def copy_from_docker(self, container_path, local_path):

        container_id = self.env.container_id
        copy_from_docker(container_id, container_path, local_path)

