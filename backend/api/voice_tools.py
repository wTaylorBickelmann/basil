"""
Function declarations for Gemini voice assistant tool calling.
"""
from google.genai import types


def build_tools():
    """
    Build the function calling tools for the assistant.

    Returns:
        List of Tool objects with function declarations
    """
    return [
        types.Tool(function_declarations=[
            types.FunctionDeclaration(
                name="create_task",
                description="Create a new task in the user's to-do list",
                parameters={
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "The task title or description"
                        },
                        "notes": {
                            "type": "string",
                            "description": "Additional notes or details about the task"
                        },
                        "due_date": {
                            "type": "string",
                            "description": "Due date in ISO format (YYYY-MM-DD) if specified"
                        },
                        "priority": {
                            "type": "integer",
                            "description": "Priority level: 0=none, 1=low, 2=medium, 3=high"
                        }
                    },
                    "required": ["title"]
                }
            ),
            types.FunctionDeclaration(
                name="create_goal",
                description="Create a new goal for the user",
                parameters={
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "The goal name or description"
                        },
                        "description": {
                            "type": "string",
                            "description": "Additional details about the goal"
                        },
                        "time_horizon": {
                            "type": "string",
                            "description": "When to achieve this goal (e.g., '1 year', '6 months')"
                        }
                    },
                    "required": ["name"]
                }
            ),
            types.FunctionDeclaration(
                name="update_task",
                description="Update an existing task",
                parameters={
                    "type": "object",
                    "properties": {
                        "id": {
                            "type": "string",
                            "description": "The task ID to update"
                        },
                        "title": {
                            "type": "string",
                            "description": "New task title"
                        },
                        "status": {
                            "type": "string",
                            "description": "New status: INBOX, TODAY, SCHEDULED, DONE, ARCHIVED"
                        },
                        "notes": {
                            "type": "string",
                            "description": "New notes"
                        }
                    },
                    "required": ["id"]
                }
            ),
        ])
    ]
