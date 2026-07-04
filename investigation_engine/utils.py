import json
import re
import logging
from typing import Dict, Any, Type, TypeVar
from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

def parse_llm_json(text: str, schema: Type[T]) -> T:
    """
    Robustly extract and parse JSON from LLM output, validating against a Pydantic schema.
    """
    # Try to find a JSON block in the text
    json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
    
    if json_match:
        json_str = json_match.group(1)
    else:
        # Fallback: attempt to find the first '{' and last '}'
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            json_str = text[start_idx:end_idx+1]
        else:
            raise ValueError(f"Could not extract JSON from LLM output: {text}")

    try:
        parsed_dict = json.loads(json_str)
        return schema.model_validate(parsed_dict)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to decode JSON: {e}\nExtracted string: {json_str}")
        raise ValueError(f"Failed to parse LLM output as JSON: {e}")
    except Exception as e:
        logger.error(f"Schema validation failed: {e}\nParsed dict: {parsed_dict}")
        raise ValueError(f"LLM output does not match schema: {e}")
