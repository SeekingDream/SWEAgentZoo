from abc import ABC, abstractmethod
from typing import Tuple


class AbstAgent(ABC):
    """Abstract base class for agents."""

    @abstractmethod
    def run(self, task: str) -> Tuple[str, str]:
        """Run the agent on the given task and return results."""
        pass

    @abstractmethod
    def empty_message(self) -> None:
        """Handle an empty message case."""
        pass

    @abstractmethod
    def reset_container(self) -> None:
        """Reset the agent's container/environment."""
        pass

    @abstractmethod
    def reset_model(self) -> None:
        """Reset the underlying model state."""
        pass
