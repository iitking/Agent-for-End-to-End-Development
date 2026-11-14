import logging
from abc import ABC, abstractmethod
from typing import Optional
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.services.llm_provider import BaseLLMProvider, get_llm_provider
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.base")


class BaseAgent(ABC):
    """Abstract base class for all specialized software engineering agents."""

    def __init__(self, name: str, llm: Optional[BaseLLMProvider] = None):
        self.name = name
        self.llm = llm or get_llm_provider()

    @abstractmethod
    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        """Executes the agent's work unit, updates the workspace, and returns a structured result."""
        pass
