
"""Basic agent class. See https://mini-swe-agent.com/latest/advanced/control_flow/ for visual explanation."""

import os
import platform
import re
import subprocess
from collections.abc import Callable
from dataclasses import asdict, dataclass

from jinja2 import Template

from src import Environment, Model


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


class NonTerminatingException(Exception):
    """Raised for conditions that can be handled by the agent."""


class FormatError(NonTerminatingException):
    """Raised when the LM's output is not in the expected format."""


class ExecutionTimeoutError(NonTerminatingException):
    """Raised when the action execution timed out."""


class TerminatingException(Exception):
    """Raised for conditions that terminate the agent."""


class Submitted(TerminatingException):
    """Raised when the LM declares that the agent has finished its task."""


class LimitsExceeded(TerminatingException):
    """Raised when the agent has reached its cost or step limit."""


class GeminiCliAgent:
    def __init__(self, model_name, env: Environment, *, config_class: Callable = GeminiCliAgentConfig, **kwargs):
        self.config = config_class(**kwargs)
        self.messages: list[dict] = []
        self.model_name = model_name
        assert model_name in [
            "gemini-2.5-pro",
            "gemini-2.5-flash-001",
            "gemini-2.5-flash-lite-001",

            "gemini-2.0-flash-001",
            "gemini-2.0-flash-lite-001",


        ]
        self.env = env

    def render_template(self, template: str, **kwargs) -> str:
        # Merge config dicts safely
        cs = {
            **asdict(self.config),
            **asdict(self.env.config),
            **platform.uname()._asdict(),
        }

        # Filter environment vars to only valid identifiers
        safe_env = {k: v for k, v in os.environ.items() if k.isidentifier()}

        return Template(template).render(**cs, **safe_env, **kwargs)



    def run(self, task: str) -> tuple[str, str]:
        """Run step() until agent is finished. Return exit status & message"""
        self.messages = []
        prompt = self.render_template(self.config.instance_template, task=task)

        cmd = f"source ~/.bashrc && cd /testbed && gemini -y -m {self.model_name} -p '{prompt}'"
        try:
            output = self.env.execute(cmd)
        except subprocess.TimeoutExpired as e:
            output = e.output.decode("utf-8", errors="replace") if e.output else ""
            e = ExecutionTimeoutError(
                self.render_template(self.config.timeout_template, action=cmd, output=output)
            )
            return type(e).__name__, str(e)
        except Exception as e:
            e = ExecutionTimeoutError(
                self.render_template(self.config.timeout_template, action=cmd, output=output)
            )
            return type(e).__name__, str(e)
        output = self.env.execute("cat /testbed/final_patch.diff")

        return 'Submitted', output['output']

    @staticmethod
    def extract_diff(patch_text: str):
        """
        Extracts all diff code blocks from the given text.
        Handles both:
        - Properly wrapped <PATCH>...</PATCH> sections
        - Standalone ```diff ... ``` blocks without wrapping tags

        Args:
            patch_text (str): The input text containing one or more diff blocks.

        Returns:
            List[str]: A list of extracted diff code blocks.
        """
        diffs = []

        # 1. Extract diffs inside <PATCH>...</PATCH>
        patch_pattern = re.compile(
            r"<PATCH>.*?```diff\s*(.*?)\s*```.*?</PATCH>",
            flags=re.DOTALL | re.IGNORECASE
        )
        diffs += [m.strip() for m in patch_pattern.findall(patch_text)]

        # 2. Extract standalone ```diff ... ``` blocks not inside <PATCH>
        standalone_pattern = re.compile(
            r"```diff\s*(.*?)\s*```",
            flags=re.DOTALL | re.IGNORECASE
        )
        for m in standalone_pattern.findall(patch_text):
            code = m.strip()
            # Avoid duplicates if already captured in <PATCH>
            if code not in diffs:
                diffs.append(code)

        return "\n\n\n".join(diffs)

    @staticmethod
    def extract_final_generated_patch(text: str) -> str:
        """
        Extracts the patch content from a string that follows the format:

        **FINAL_GENERATED_PATCH**
        ```diff
        GENERATED_PATCH
        ```

        Returns the patch string without the surrounding markers.
        """
        pattern = r"\*\*FINAL_GENERATED_PATCH\*\*\s*```diff\s*(.*?)\s*```"
        match = re.search(pattern, text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""



