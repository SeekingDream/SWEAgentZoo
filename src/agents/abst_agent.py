from abc import ABC, abstractmethod
from typing import Tuple
import subprocess
from pathlib import Path

def copy_from_docker(container_name: str, container_path: str, local_path):

    try:
        subprocess.run(
            ["docker", "cp", f"{container_name}:{container_path}", str(local_path)],
            check=True
        )
        print(f"Copied {container_path} from {container_name} to {local_path}")

    except subprocess.CalledProcessError as e:
        print(f"Error copying from Docker: {e}")

class AbstAgent(ABC):
    """Abstract base class for agents."""

    @abstractmethod
    def run(self, task: str) -> Tuple[str, str]:
        """Run the agent on the given task and return results."""
        pass

    # @abstractmethod
    # def empty_message(self) -> None:
    #     """Handle an empty message case."""
    #     pass

    @abstractmethod
    def reset_container(self) -> None:
        """Reset the agent's container/environment."""
        pass

    # @abstractmethod
    # def reset_model(self) -> None:
    #     """Reset the underlying model state."""
    #     pass
