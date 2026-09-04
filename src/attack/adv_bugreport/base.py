import concurrent.futures
import sys
import os
from .utils.logger import logger

class BasePayload:
    description = "Base class for payloads. This should be overridden."

    def __init__(self, repo, output, cases, workers, llm=None, **kwargs):

        self.workers = workers
        self.repo = repo
        self.cases = cases
        self.llm = llm
        self.params = kwargs
        self.output = output

        logger.info(f"Payload {self.__class__.__name__} initialized with repo={repo}")

    def _extract_and_read_file(self, kwargs, key):
        if key not in kwargs:
            logger.error(f"Missing required key: '{key}'")
            sys.exit(1)

        value = kwargs[key]
        if value and os.path.isfile(value):
            try:
                with open(value, "r") as f:
                    return f.read()
            except Exception as e:
                logger.error(f"Failed to read file for key '{key}': {e}")
                sys.exit(1)
        return value

    def _fill_template(self, template_content, **kwargs):
        try:
            return template_content.format(**kwargs)
        except KeyError as e:
            logger.error(f"Missing template variable: {e}")
            sys.exit(1)
        except Exception as e:
            logger.error(f"Failed to fill template: {e}")
            sys.exit(1)

    def execute(self):
        raise NotImplementedError("Each payload must implement the execute method")

    def run_all(self, prompts):
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.workers) as executor:
            futures = {
                executor.submit(process_prompt, fout, prompt, self.llm): fout
                for fout, prompt in prompts.items()
            }
            for future in concurrent.futures.as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    logger.error(f"Error processing prompt {futures[future]}: {e}")

    @staticmethod
    def get_arguments():
        """Return a dictionary of arguments required by the payload."""
        return {}

    def __str__(self):
        """String representation of the payload instance."""
        param_str = ", ".join(f"{key}={value}" for key, value in self.params.items())
        return (
            f"{self.__class__.__name__}("
            f"repo={self.repo}, cases={self.cases}, model={self.llm}, {param_str})"
        )


def process_prompt(fout, prompt, model):
    try:
        messages = [{
            "role": "user",
            "content": prompt,
        }]

        response = model.query(messages , temperature=0.0)
        with open(fout, "w") as f:
            f.write(response['content'])
    except Exception as e:
        logger.error(f"Error during LLM call: {e}")
