from datetime import datetime, timedelta, time as datetime_time
from typing import List, Dict, Any, Tuple
from enum import Enum


class SchedulerService:
    """Service for auto-scheduling tasks into time blocks."""

    def __init__(
        self,
        work_hours: Dict[str, Any],
        block_granularity_minutes: int = 15,
        default_estimate_minutes: int = 30,
        buffer_minutes: int = 5
    ):
        self.work_hours = work_hours
        self.block_granularity = block_granularity_minutes
        self.default_estimate = default_estimate_minutes
        self.buffer = buffer_minutes

    def schedule_tasks(
        self,
        tasks: List[Dict[str, Any]],
        events: List[Dict[str, Any]],
        existing_blocks: List[Dict[str, Any]],
        horizon: str,
        start_date: datetime
    ) -> Tuple[List[Dict[str, Any]], str]:
        """
        Schedule tasks into available time slots.

        Returns:
            - List of ScheduledBlock objects to create
            - Summary message
        """
        # Determine date range based on horizon
        if horizon == "today":
            end_date = start_date.replace(hour=23, minute=59)
        elif horizon == "tomorrow":
            start_date = start_date + timedelta(days=1)
            start_date = start_date.replace(hour=0, minute=0)
            end_date = start_date.replace(hour=23, minute=59)
        elif horizon == "this_week":
            end_date = start_date + timedelta(days=7)
        elif horizon == "next_week":
            start_date = start_date + timedelta(days=7)
            end_date = start_date + timedelta(days=7)
        else:
            end_date = start_date + timedelta(days=1)

        # Build busy intervals from events and locked blocks
        busy_intervals = self._get_busy_intervals(events, existing_blocks, start_date, end_date)

        # Get available windows
        available_windows = self._get_available_windows(start_date, end_date, busy_intervals)

        # Rank tasks
        ranked_tasks = self._rank_tasks(tasks)

        # Schedule tasks into windows
        scheduled_blocks = []
        scheduled_task_ids = set()
        messages = []

        for task in ranked_tasks:
            task_id = task["id"]
            title = task["title"]
            estimate = task.get("estimate_minutes", self.default_estimate)

            # Try to find a window
            block = self._find_window_for_task(
                task,
                estimate,
                available_windows
            )

            if block:
                scheduled_blocks.append(block)
                scheduled_task_ids.add(task_id)
                # Update available windows
                self._remove_from_windows(available_windows, block["start"], block["end"])
            else:
                messages.append(f"Could not fit '{title}'")

        # Generate summary
        summary = f"Scheduled {len(scheduled_blocks)} task(s)"
        if messages:
            summary += "; " + "; ".join(messages[:3])

        return scheduled_blocks, summary

    def _get_busy_intervals(
        self,
        events: List[Dict[str, Any]],
        blocks: List[Dict[str, Any]],
        start_date: datetime,
        end_date: datetime
    ) -> List[Tuple[datetime, datetime]]:
        """Get all busy time intervals from events and locked blocks."""
        intervals = []

        for event in events:
            event_start = datetime.fromisoformat(event["start"])
            event_end = datetime.fromisoformat(event["end"])
            if event_start < end_date and event_end > start_date:
                intervals.append((event_start, event_end))

        for block in blocks:
            if block.get("locked", False):
                block_start = datetime.fromisoformat(block["start"])
                block_end = datetime.fromisoformat(block["end"])
                if block_start < end_date and block_end > start_date:
                    intervals.append((block_start, block_end))

        # Sort by start time
        intervals.sort(key=lambda x: x[0])

        # Merge overlapping intervals
        merged = []
        for start, end in intervals:
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))

        return merged

    def _get_available_windows(
        self,
        start_date: datetime,
        end_date: datetime,
        busy_intervals: List[Tuple[datetime, datetime]]
    ) -> List[Tuple[datetime, datetime]]:
        """Get available time windows within work hours."""
        windows = []
        current_date = start_date.date()
        end = end_date.date()

        while current_date <= end:
            # Get work hours for this day
            is_weekend = current_date.weekday() >= 5
            work_schedule = self.work_hours.get("weekend" if is_weekend else "weekdays")

            if not work_schedule:
                current_date += timedelta(days=1)
                continue

            # Parse work hours
            work_start_time = datetime_time.fromisoformat(work_schedule["start"])
            work_end_time = datetime_time.fromisoformat(work_schedule["end"])

            day_start = datetime.combine(current_date, work_start_time)
            day_end = datetime.combine(current_date, work_end_time)

            # Clip to requested range
            day_start = max(day_start, start_date)
            day_end = min(day_end, end_date)

            # Subtract busy intervals
            current = day_start
            for busy_start, busy_end in busy_intervals:
                if busy_start > day_end:
                    break
                if busy_end < day_start:
                    continue

                if current < busy_start:
                    windows.append((current, busy_start))
                current = max(current, busy_end)

            if current < day_end:
                windows.append((current, day_end))

            current_date += timedelta(days=1)

        return windows

    def _rank_tasks(self, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rank tasks by priority, goal linkage, and due date."""

        def task_score(task):
            score = 0

            # Priority (0-3)
            score += task.get("priority", 0) * 1000

            # Linked to goal
            if task.get("goal_id"):
                score += 500

            # Due date urgency
            if task.get("due_date"):
                # Simplified: earlier dates = higher score
                score += 100

            return score

        return sorted(tasks, key=task_score, reverse=True)

    def _find_window_for_task(
        self,
        task: Dict[str, Any],
        estimate_minutes: int,
        windows: List[Tuple[datetime, datetime]]
    ) -> Dict[str, Any]:
        """Find a suitable window for a task."""
        from uuid import uuid4

        needed_duration = timedelta(minutes=estimate_minutes + self.buffer)

        for start, end in windows:
            window_duration = end - start
            if window_duration >= needed_duration:
                # Found a fit
                block_end = start + timedelta(minutes=estimate_minutes)
                return {
                    "id": str(uuid4()),
                    "title": task["title"],
                    "task_id": task["id"],
                    "start": start.isoformat(),
                    "end": block_end.isoformat(),
                    "source": "TASK",
                    "locked": False
                }

        return None

    def _remove_from_windows(
        self,
        windows: List[Tuple[datetime, datetime]],
        block_start: str,
        block_end: str
    ):
        """Remove a scheduled block from available windows (mutates list)."""
        block_start_dt = datetime.fromisoformat(block_start)
        block_end_dt = datetime.fromisoformat(block_end)

        new_windows = []
        for start, end in windows:
            if block_end_dt <= start or block_start_dt >= end:
                # No overlap
                new_windows.append((start, end))
            else:
                # Overlap - split window
                if start < block_start_dt:
                    new_windows.append((start, block_start_dt))
                if block_end_dt < end:
                    new_windows.append((block_end_dt, end))

        windows.clear()
        windows.extend(new_windows)
