import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()


class AssistantService:
    """Service for interacting with Gemini AI assistant using the new google.genai SDK."""

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")

        # Initialize the new client
        self.client = genai.Client(api_key=api_key)

        # Store chat sessions by user/device (for v1, we'll use a single global chat)
        self.chat = None
        self.tools = self._build_tools()

    def _build_tools(self) -> List[types.Tool]:
        """Build function declarations for Gemini."""

        tools = [
            types.Tool(
                function_declarations=[
                    types.FunctionDeclaration(
                        name="create_tasks",
                        description="Create one or more new tasks",
                        parameters={
                            "type": "object",
                            "properties": {
                                "tasks": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "title": {"type": "string", "description": "Task title"},
                                            "notes": {"type": "string", "description": "Additional notes"},
                                            "project_id": {"type": "string", "description": "Associated project ID"},
                                            "goal_id": {"type": "string", "description": "Associated goal ID"},
                                            "estimate_minutes": {"type": "integer", "description": "Estimated duration in minutes"},
                                            "priority": {"type": "integer", "description": "Priority level 0-3 (0=low, 3=critical)"},
                                        },
                                        "required": ["title"]
                                    }
                                }
                            },
                            "required": ["tasks"]
                        }
                    ),
                    types.FunctionDeclaration(
                        name="update_task",
                        description="Update an existing task",
                        parameters={
                            "type": "object",
                            "properties": {
                                "id": {"type": "string", "description": "Task ID"},
                                "patch": {"type": "object", "description": "Fields to update"}
                            },
                            "required": ["id", "patch"]
                        }
                    ),
                    types.FunctionDeclaration(
                        name="move_task",
                        description="Move a task to a different status column",
                        parameters={
                            "type": "object",
                            "properties": {
                                "id": {"type": "string", "description": "Task ID"},
                                "status": {
                                    "type": "string",
                                    "description": "New status",
                                    "enum": ["INBOX", "NEXT", "SCHEDULED", "WAITING", "SOMEDAY", "DONE"]
                                }
                            },
                            "required": ["id", "status"]
                        }
                    ),
                    types.FunctionDeclaration(
                        name="create_goal",
                        description="Create a new goal",
                        parameters={
                            "type": "object",
                            "properties": {
                                "name": {"type": "string", "description": "Goal name"},
                                "description": {"type": "string", "description": "Goal description"},
                                "time_horizon": {
                                    "type": "string",
                                    "description": "Time horizon",
                                    "enum": ["WEEK", "MONTH", "QUARTER", "YEAR"]
                                },
                                "metric": {"type": "object", "description": "Success metric"}
                            },
                            "required": ["name"]
                        }
                    ),
                    types.FunctionDeclaration(
                        name="create_event",
                        description="Create a calendar event",
                        parameters={
                            "type": "object",
                            "properties": {
                                "title": {"type": "string", "description": "Event title"},
                                "start": {"type": "string", "description": "ISO datetime string (e.g., 2024-01-15T14:00:00)"},
                                "end": {"type": "string", "description": "ISO datetime string"},
                                "notes": {"type": "string", "description": "Event notes"},
                                "locked": {"type": "boolean", "description": "Whether event is locked"}
                            },
                            "required": ["title", "start", "end"]
                        }
                    ),
                    types.FunctionDeclaration(
                        name="create_block",
                        description="Create a scheduled time block",
                        parameters={
                            "type": "object",
                            "properties": {
                                "title": {"type": "string", "description": "Block title"},
                                "task_id": {"type": "string", "description": "Associated task ID"},
                                "habit_id": {"type": "string", "description": "Associated habit ID"},
                                "start": {"type": "string", "description": "ISO datetime string"},
                                "end": {"type": "string", "description": "ISO datetime string"},
                                "locked": {"type": "boolean", "description": "Whether block is locked"}
                            },
                            "required": ["title", "start", "end"]
                        }
                    ),
                ]
            )
        ]

        return tools

    async def process_turn(
        self,
        message: str,
        context_snapshot: Optional[Dict[str, Any]] = None,
        timezone: str = "UTC",
        now: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process a user message and return assistant response with operations."""

        try:
            # Initialize chat if needed
            if self.chat is None:
                system_instruction = self._build_system_instruction(timezone, now)
                self.chat = self.client.chats.create(
                    model="gemini-2.5-flash",
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        tools=self.tools,
                        temperature=0.7,
                    )
                )

            # Add context about current data to the message
            context_prefix = self._build_context_prefix(context_snapshot)
            full_message = f"{context_prefix}\n\nUser: {message}"

            # Send message and get response
            response = self.chat.send_message(message=full_message)

            # Extract operations from function calls
            ops = self._extract_operations_from_response(response)

            # Get text response
            reply_text = ""
            if hasattr(response, 'text') and response.text:
                reply_text = response.text
            elif not reply_text.strip():
                reply_text = self._generate_text_response(ops, message)

            # Generate summary of changes
            summary = self._generate_summary(ops)

            return {
                "reply_text": reply_text,
                "ops": ops,
                "summary": summary
            }

        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                "reply_text": f"I encountered an error: {str(e)}",
                "ops": [],
                "summary": "Error processing request"
            }

    def _build_system_instruction(self, timezone: str, now: Optional[str]) -> str:
        """Build system instruction for the assistant."""
        current_time = now or datetime.now().isoformat()

        return f"""You are Basil, a personal AI scheduling assistant. You help users manage their tasks, goals, habits, and schedule.

Current time: {current_time}
Timezone: {timezone}

Your capabilities:
- Create and organize tasks into projects
- Set and track goals
- Build habits
- Auto-schedule tasks into time blocks
- Provide scheduling recommendations

Guidelines:
- Be proactive but respectful of user preferences
- Always explain what changes you're making
- Prioritize important and urgent tasks
- Respect work hours and break times
- Learn from user feedback to improve scheduling
- Remember context from earlier in the conversation
"""

    def _build_context_prefix(self, context_snapshot: Optional[Dict[str, Any]]) -> str:
        """Build context prefix with current data snapshot."""
        if not context_snapshot:
            return ""

        parts = ["Current data snapshot:"]

        # Tasks
        if "tasks" in context_snapshot and context_snapshot['tasks']:
            parts.append(f"\nTasks ({len(context_snapshot['tasks'])}):")
            for task in context_snapshot['tasks']:
                task_str = f"  - [{task.get('status', 'INBOX')}] {task.get('title', 'Untitled')}"
                if task.get('notes'):
                    task_str += f" | Notes: {task['notes']}"
                if task.get('priority'):
                    task_str += f" | Priority: {task['priority']}"
                if task.get('due_date'):
                    task_str += f" | Due: {task['due_date']}"
                parts.append(task_str)

        # Goals
        if "goals" in context_snapshot and context_snapshot['goals']:
            parts.append(f"\nGoals ({len(context_snapshot['goals'])}):")
            for goal in context_snapshot['goals']:
                goal_str = f"  - {goal.get('name', 'Untitled')}"
                if goal.get('description'):
                    goal_str += f" | {goal['description']}"
                if goal.get('time_horizon'):
                    goal_str += f" | Horizon: {goal['time_horizon']}"
                parts.append(goal_str)

        # Events
        if "events" in context_snapshot and context_snapshot['events']:
            parts.append(f"\nEvents ({len(context_snapshot['events'])}):")
            for event in context_snapshot['events']:
                event_str = f"  - {event.get('title', 'Untitled')} | {event.get('start', '')} to {event.get('end', '')}"
                if event.get('notes'):
                    event_str += f" | Notes: {event['notes']}"
                parts.append(event_str)

        # Scheduled blocks
        if "blocks" in context_snapshot and context_snapshot['blocks']:
            parts.append(f"\nScheduled blocks ({len(context_snapshot['blocks'])}):")
            for block in context_snapshot['blocks']:
                block_str = f"  - {block.get('title', 'Untitled')} | {block.get('start', '')} to {block.get('end', '')}"
                parts.append(block_str)

        return "\n".join(parts)

    def _extract_operations_from_response(self, response) -> List[Dict[str, Any]]:
        """Extract operation objects from Gemini function calls."""
        ops = []

        # Debug: Print response structure
        print(f"[DEBUG] Response type: {type(response)}")
        print(f"[DEBUG] Has candidates: {hasattr(response, 'candidates')}")

        # Check if response has function calls
        if hasattr(response, 'candidates'):
            print(f"[DEBUG] Number of candidates: {len(response.candidates)}")
            for i, candidate in enumerate(response.candidates):
                print(f"[DEBUG] Candidate {i}: has content = {hasattr(candidate, 'content')}")
                if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                    print(f"[DEBUG] Candidate {i}: number of parts = {len(candidate.content.parts)}")
                    for j, part in enumerate(candidate.content.parts):
                        print(f"[DEBUG] Part {j}: has function_call = {hasattr(part, 'function_call')}")
                        if hasattr(part, 'function_call'):
                            fc = part.function_call
                            print(f"[DEBUG] Function call object: {fc}")
                            function_ops = self._function_call_to_operation(fc)
                            if function_ops:
                                ops.extend(function_ops)

        print(f"[DEBUG] Total operations extracted: {len(ops)}")
        return ops

    def _function_call_to_operation(self, function_call) -> Optional[List[Dict[str, Any]]]:
        """Convert a Gemini function call to Operation object(s)."""
        from uuid import uuid4

        # Handle None or invalid function call
        if function_call is None:
            print("[DEBUG] Received None function_call")
            return []

        if not hasattr(function_call, 'name'):
            print(f"[DEBUG] Function call missing 'name' attribute: {function_call}")
            return []

        func_name = function_call.name

        # Extract args - convert to dict
        args = {}
        if hasattr(function_call, 'args') and function_call.args:
            # Handle different types of args objects
            if hasattr(function_call.args, 'items'):
                args = dict(function_call.args.items())
            elif isinstance(function_call.args, dict):
                args = function_call.args
            else:
                try:
                    args = dict(function_call.args)
                except Exception as e:
                    print(f"[DEBUG] Error converting args: {e}")
                    args = {}

        # Debug logging
        print(f"[DEBUG] Function call: {func_name}")
        print(f"[DEBUG] Args: {args}")

        ops = []

        # Handle create_tasks specially - it creates multiple operations
        if func_name == "create_tasks":
            tasks = args.get("tasks", [])
            for task_data in tasks:
                ops.append({
                    "op_id": str(uuid4()),
                    "ts": datetime.utcnow().isoformat(),
                    "source": "ASSISTANT",
                    "type": "UPSERT_TASK",
                    "payload": task_data
                })

        # Handle update_task
        elif func_name == "update_task":
            task_id = args.get("id")
            patch = args.get("patch", {})
            ops.append({
                "op_id": str(uuid4()),
                "ts": datetime.utcnow().isoformat(),
                "source": "ASSISTANT",
                "type": "UPSERT_TASK",
                "payload": {"id": task_id, **patch}
            })

        # Handle move_task
        elif func_name == "move_task":
            ops.append({
                "op_id": str(uuid4()),
                "ts": datetime.utcnow().isoformat(),
                "source": "ASSISTANT",
                "type": "UPSERT_TASK",
                "payload": {"id": args.get("id"), "status": args.get("status")}
            })

        # Handle create_goal
        elif func_name == "create_goal":
            ops.append({
                "op_id": str(uuid4()),
                "ts": datetime.utcnow().isoformat(),
                "source": "ASSISTANT",
                "type": "UPSERT_GOAL",
                "payload": args
            })

        # Handle create_event
        elif func_name == "create_event":
            ops.append({
                "op_id": str(uuid4()),
                "ts": datetime.utcnow().isoformat(),
                "source": "ASSISTANT",
                "type": "UPSERT_EVENT",
                "payload": args
            })

        # Handle create_block
        elif func_name == "create_block":
            # Derive source from whether task_id or habit_id is present
            source = "MANUAL"
            if args.get("task_id"):
                source = "TASK"
            elif args.get("habit_id"):
                source = "HABIT"

            ops.append({
                "op_id": str(uuid4()),
                "ts": datetime.utcnow().isoformat(),
                "source": "ASSISTANT",
                "type": "UPSERT_BLOCK",
                "payload": {**args, "source": source}
            })

        return ops

    def _generate_summary(self, ops: List[Dict[str, Any]]) -> str:
        """Generate a human-readable summary of operations."""
        if not ops:
            return "No changes made"

        summary_parts = []
        task_count = 0
        goal_count = 0
        event_count = 0
        block_count = 0

        for op in ops:
            op_type = op.get("type", "")
            if op_type == "UPSERT_TASK":
                task_count += 1
            elif op_type == "UPSERT_GOAL":
                goal_count += 1
            elif op_type == "UPSERT_EVENT":
                event_count += 1
            elif op_type == "UPSERT_BLOCK":
                block_count += 1

        if task_count > 0:
            summary_parts.append(f"Created/updated {task_count} task(s)")
        if goal_count > 0:
            summary_parts.append(f"Created/updated {goal_count} goal(s)")
        if event_count > 0:
            summary_parts.append(f"Created/updated {event_count} event(s)")
        if block_count > 0:
            summary_parts.append(f"Created/updated {block_count} block(s)")

        return "; ".join(summary_parts) if summary_parts else "Made updates"

    def _generate_text_response(self, ops: List[Dict[str, Any]], message: str) -> str:
        """Generate a text response when the model doesn't provide one."""
        if not ops:
            return "I understand your request, but I'm not sure how to help with that."

        # Generate a simple confirmation based on operations
        summary = self._generate_summary(ops)
        return f"Done! {summary}"
