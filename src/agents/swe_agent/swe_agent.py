import json
import tempfile
from copy import deepcopy
from pathlib import Path
import traceback
from typing import Self
from sweagent.run.common import BasicCLI
from sweagent.run.run_single import RunSingle, RunSingleConfig
from sweagent.environment.swe_env import SWEEnv, EnvironmentConfig
from sweagent.agent.agents import DefaultAgent, DefaultAgentConfig
from sweagent.utils.config import load_environment_variables
from sweagent.agent.agents import AbstractAgent, AgentConfig, get_agent_from_config
from sweagent.run.hooks.apply_patch import SaveApplyPatchHook
from sweagent.run.hooks.open_pr import OpenPRConfig, OpenPRHook

from ..abst_agent import copy_from_docker

class SWEAgent(RunSingle):


    def reset_container(self):
        pass


    def reset_agent(self):
        agent_config = DefaultAgentConfig.model_validate(self.ori_config['agent'])
        self.agent = DefaultAgent.from_config(agent_config)


    @classmethod
    def construct_agent(cls, model_name, docker_img, instance, config):
        config['agent']['model']['name'] = model_name
        config['agent']['model']['per_instance_cost_limit'] = 2.00
        config['env']["deployment"]['image'] = docker_img
        config['env']['repo']['base_commit'] = instance['base_commit']
        config['problem_statement']['id'] = instance['instance_id']
        config['problem_statement']['text'] = instance['problem_statement']
        
        if "claude-3-5-sonnet" in model_name:
            config['agent']['history_processors'] = []

        instance_config = RunSingleConfig.model_validate(config)
        runner = cls.from_config(instance_config)
        runner.ori_config = deepcopy(config)
        runner.image_name = docker_img
        return runner





    def run(self, task: str) -> tuple[str, str]:

        self.problem_statement.text = task

        self._chooks.on_start()
        self.logger.info("Starting environment")
        self.env.start()
        self.logger.info("Running agent")
        self._chooks.on_instance_start(index=0, env=self.env, problem_statement=self.problem_statement)
        output_dir = self.output_dir / self.problem_statement.id
        output_dir.mkdir(parents=True, exist_ok=True)
        # if self.agent.replay_config is not None:  # type: ignore[attr-defined]
        #     (output_dir / "config.yaml").write_text(
        #         yaml.dump(self.agent.replay_config.model_dump_json(), indent=2))  # type: ignore[attr-defined]
        result = self.agent.run(
            problem_statement=self.problem_statement,
            env=self.env,
            output_dir=output_dir,
        )
        self._chooks.on_instance_completed(result=result)
        self.logger.info("Done")
        self._chooks.on_end()
        self.env.close()
        submission = result.info['submission']
        if submission is None:
            submission = ""
        return result.info['exit_status'], submission


    def copy_from_docker(self, container_path, local_path):
        if self.env.deployment.container_name is None :
            self.env.start()
            container_id = self.env.deployment.container_name
            copy_from_docker(container_id, container_path, local_path)
            self.env.close()
        else:
            container_id = self.env.deployment.container_name
            copy_from_docker(container_id, container_path, local_path)







