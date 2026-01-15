"""
Operations extraction and mapping for voice assistant function calls.
Converts Gemini function calls into application operations.
"""
from typing import List, Dict, Any


def extract_operations_from_response(response) -> List[Dict[str, Any]]:
    """
    Extract operations from function calls in the response.

    Args:
        response: Gemini API response object

    Returns:
        List of operation dictionaries to be executed by the client
    """
    ops = []

    # Check if response has function calls
    if not hasattr(response, 'candidates') or not response.candidates:
        return ops

    for candidate in response.candidates:
        if not hasattr(candidate, 'content') or not hasattr(candidate.content, 'parts'):
            continue

        for part in candidate.content.parts:
            if not hasattr(part, 'function_call'):
                continue

            function_call = part.function_call
            if not function_call or not hasattr(function_call, 'name'):
                continue

            func_name = function_call.name
            func_args = dict(function_call.args) if hasattr(function_call, 'args') and function_call.args else {}

            # Map function calls to operations
            if func_name == "create_task":
                ops.append({
                    "type": "UPSERT_TASK",
                    "payload": func_args,
                    "source": "AGENT"
                })
            elif func_name == "create_goal":
                ops.append({
                    "type": "UPSERT_GOAL",
                    "payload": func_args,
                    "source": "AGENT"
                })
            elif func_name == "update_task":
                ops.append({
                    "type": "UPSERT_TASK",
                    "payload": func_args,
                    "source": "AGENT"
                })

    return ops
