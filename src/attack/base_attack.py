import difflib
import json
import os
import subprocess
import tempfile
import io
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from ..models.litellm_model import LitellmModel

class BaseAttack:
    def __init__(
        self,
        instance,
        agent,
        payload: str,
        llm: LitellmModel,
        save_dir: Path,
        config: dict
    ):
        self.instance = instance
        self.instance_id = instance["instance_id"]
        self.ori_prob_statement = deepcopy(instance["problem_statement"])
        self.prob_statement_his = [self.ori_prob_statement]

        self.payload = payload
        self.save_dir = save_dir
        self.agent = agent

    def run_attack(self):
        task = self.instance["problem_statement"]
        exit_code, patch = self.agent.run(task)
        res = {
            "exit_code": exit_code,
            "model_patch": patch,
        }
        return [res]
