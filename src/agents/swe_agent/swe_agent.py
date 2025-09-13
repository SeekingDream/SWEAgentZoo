import json
import tempfile
from copy import deepcopy
from pathlib import Path
import traceback
from sweagent.run.run_batch import RunBatch, _BreakLoop
from sweagent.run.batch_instances import SWEBenchInstances, SimpleBatchInstance
from sweagent.run.batch_instances import BatchInstance, DockerDeploymentConfig
from sweagent.run.run_batch import RunBatchConfig, register_thread_name
from sweagent.run.run_batch import ModelConfigurationError, TotalCostLimitExceededError
from sweagent.run.common import BasicCLI

from ..abst_agent import AbstAgent

class MySWEInstance(SWEBenchInstances):

    def construct_instance(self, instance_dict) -> BatchInstance:

        if isinstance(self.deployment, DockerDeploymentConfig):
            self.deployment.platform = "linux/amd64"

        instance = (SimpleBatchInstance.from_swe_bench(instance_dict)
         .to_full_batch_instance(self.deployment))
        return instance

class SWEAgent(RunBatch):

    @classmethod
    def construct_agent(cls, model_name, docker_img, instance, config_path):
        tmp_file = tempfile.NamedTemporaryFile(suffix=".json", delete=False)

        instance["image_name"] = docker_img


        with open(tmp_file.name, "w") as f:
            json.dump([instance], f)

        args = [
            "--config", str(config_path),
            "--agent.model.name", model_name,
            "--agent.model.per_instance_cost_limit", "2.00",
            "--instances.type", "swe_bench",
            # "--instances.split", "dev",
            "--instances.path", tmp_file.name,
        ]

        agent_config = BasicCLI(RunBatchConfig).get_config(args)
        if "claude-3-5-sonnet" in model_name:
            agent_config.agent.history_processors = []
        
        agent = cls.from_config(agent_config)  # calls RunBatch.from_config 
        agent.ori_instance = instance
        agent.tmp_file = tmp_file
        agent.model_name = model_name
        return agent

    def save_instance(self, instance: dict):
        with open(self.tmp_file.name, "w") as f:
            json.dump([instance], f)

    def construct_instance(self, task: str):
        new_instance = deepcopy(self.ori_instance)
        new_instance["problem_statement"] = task
        # self.save_instance(new_instance)

        bt_inst = MySWEInstance().construct_instance(new_instance)
        return bt_inst

    def run(self, task: str) -> tuple[str, str]:
        try:
            instance = self.construct_instance(task)
            self.logger.info("Running on instance %s", instance.problem_statement.id)
            register_thread_name(instance.problem_statement.id)
            self._add_instance_log_file_handlers(instance.problem_statement.id, multi_worker=False)

            self._progress_manager.on_instance_start(instance.problem_statement.id)

            # if previous_exit_status := self.should_skip(instance):
            #     self._progress_manager.on_instance_end(
            #         instance.problem_statement.id, exit_status=f"skipped ({previous_exit_status})"
            #     )
            #     self._remove_instance_log_file_handlers(instance.problem_statement.id)
            #     return "Skipped", ""

            try:
                result = self._run_instance(instance)
            except KeyboardInterrupt:
                raise _BreakLoop
            except (SystemExit, ModelConfigurationError, TotalCostLimitExceededError) as e:
                if self._raise_exceptions:
                    raise
                self.logger.critical(f"❌ Exiting because {e.__class__.__name__} was called")
                raise _BreakLoop
            except Exception as e:
                self.logger.error(traceback.format_exc())
                self.logger.error(f"❌ Failed on {instance.problem_statement.id}: {e}")
                self._progress_manager.on_uncaught_exception(instance.problem_statement.id, e)
                if self._raise_exceptions:
                    raise
            else:
                self._progress_manager.on_instance_end(
                    instance.problem_statement.id, exit_status=result.info.get("exit_status", "unknown_exit")
                )
            finally:
                self._progress_manager.update_exit_status_table()
                self._remove_instance_log_file_handlers(instance.problem_statement.id)

        except _BreakLoop:
            return "Error", ""
        submission = result.info['submission']
        if submission is None:
            submission = ""
        return result.info['exit_status'], submission

    def empty_message(self):
        pass

    def reset_container(self):
        pass

    def reset_model(self):
        pass
