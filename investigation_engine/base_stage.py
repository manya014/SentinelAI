from abc import ABC, abstractmethod
from typing import Dict, Any

class InvestigationStage(ABC):
    """Abstract base class for all investigation stages."""

    @abstractmethod
    async def execute(self, incident: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the stage logic.
        
        Args:
            incident: The incident SQLAlchemy model.
            context: A dictionary containing outputs from previous stages.
            
        Returns:
            A dictionary containing the output of this stage, which will be merged into the context.
        """
        pass
