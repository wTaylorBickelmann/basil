"""
Context snapshot builder for voice assistant.
Formats user data (tasks, goals, events, blocks) for the AI assistant.
"""
from typing import Dict, Any


def build_context_prefix(context_snapshot: Dict[str, Any]) -> str:
    """
    Build context prefix with current data snapshot.

    Args:
        context_snapshot: Dictionary containing user's current data

    Returns:
        Formatted string representation of the context
    """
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
            event_str = f"  - {event.get('title', 'Untitled')}"
            if event.get('start_time'):
                event_str += f" | Start: {event['start_time']}"
            if event.get('end_time'):
                event_str += f" | End: {event['end_time']}"
            parts.append(event_str)

    # Blocks
    if "blocks" in context_snapshot and context_snapshot['blocks']:
        parts.append(f"\nTime Blocks ({len(context_snapshot['blocks'])}):")
        for block in context_snapshot['blocks']:
            block_str = f"  - {block.get('title', 'Untitled')}"
            if block.get('start_time'):
                block_str += f" | {block['start_time']}"
            if block.get('duration_minutes'):
                block_str += f" | {block['duration_minutes']}min"
            parts.append(block_str)

    return "\n".join(parts)
