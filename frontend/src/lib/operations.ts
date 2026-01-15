import { db, Operation, OperationType, OperationSource, Task, TaskStatus } from './db';
import { v4 as uuidv4 } from 'uuid';

// Re-export types for convenience
export { OperationType, OperationSource } from './db';

export async function applyOperation(op: Operation): Promise<void> {
  const { type, payload } = op;

  switch (type) {
    case OperationType.UPSERT_TASK:
      await upsertTask(payload);
      break;

    case OperationType.DELETE_TASK:
      await deleteTask(payload.id);
      break;

    case OperationType.UPSERT_PROJECT:
      await upsertProject(payload);
      break;

    case OperationType.DELETE_PROJECT:
      await deleteProject(payload.id);
      break;

    case OperationType.UPSERT_GOAL:
      await upsertGoal(payload);
      break;

    case OperationType.DELETE_GOAL:
      await deleteGoal(payload.id);
      break;

    case OperationType.UPSERT_HABIT:
      await upsertHabit(payload);
      break;

    case OperationType.DELETE_HABIT:
      await deleteHabit(payload.id);
      break;

    case OperationType.UPSERT_EVENT:
      await upsertEvent(payload);
      break;

    case OperationType.DELETE_EVENT:
      await deleteEvent(payload.id);
      break;

    case OperationType.UPSERT_BLOCK:
      await upsertBlock(payload);
      break;

    case OperationType.DELETE_BLOCK:
      await deleteBlock(payload.id);
      break;

    case OperationType.UPDATE_PROFILE:
      await updateProfile(payload);
      break;

    default:
      console.warn('Unknown operation type:', type);
  }
}

async function upsertTask(data: any): Promise<void> {
  const existing = data.id ? await db.tasks.get(data.id) : undefined;

  const now = new Date().toISOString();

  const task: Task = {
    ...existing,
    ...data,
    updated_at: now,
    rev: (existing?.rev || 0) + 1,
  };

  if (!task.id) task.id = uuidv4();
  if (!task.created_at) task.created_at = now;
  if (!task.tags) task.tags = [];
  if (!task.notes) task.notes = '';
  if (!task.status) task.status = TaskStatus.INBOX;
  if (task.priority === undefined) task.priority = 0;

  await db.tasks.put(task);
}

async function deleteTask(id: string): Promise<void> {
  await db.tasks.update(id, { deleted_at: new Date().toISOString() });
}

async function upsertProject(data: any): Promise<void> {
  const existing = data.id ? await db.projects.get(data.id) : undefined;
  const now = new Date().toISOString();

  const project = {
    ...existing,
    ...data,
    updated_at: now,
    rev: (existing?.rev || 0) + 1,
  };

  if (!project.id) project.id = uuidv4();
  if (!project.created_at) project.created_at = now;

  await db.projects.put(project);
}

async function deleteProject(id: string): Promise<void> {
  await db.projects.update(id, { deleted_at: new Date().toISOString() });
}

async function upsertGoal(data: any): Promise<void> {
  const existing = data.id ? await db.goals.get(data.id) : undefined;
  const now = new Date().toISOString();

  const goal = {
    ...existing,
    ...data,
    updated_at: now,
    rev: (existing?.rev || 0) + 1,
  };

  if (!goal.id) goal.id = uuidv4();
  if (!goal.created_at) goal.created_at = now;
  if (goal.active === undefined) goal.active = true;
  if (!goal.description) goal.description = '';

  await db.goals.put(goal);
}

async function deleteGoal(id: string): Promise<void> {
  await db.goals.update(id, { deleted_at: new Date().toISOString() });
}

async function upsertHabit(data: any): Promise<void> {
  const existing = data.id ? await db.habits.get(data.id) : undefined;
  const now = new Date().toISOString();

  const habit = {
    ...existing,
    ...data,
    updated_at: now,
    rev: (existing?.rev || 0) + 1,
  };

  if (!habit.id) habit.id = uuidv4();
  if (!habit.created_at) habit.created_at = now;

  await db.habits.put(habit);
}

async function deleteHabit(id: string): Promise<void> {
  await db.habits.update(id, { deleted_at: new Date().toISOString() });
}

async function upsertEvent(data: any): Promise<void> {
  const existing = data.id ? await db.events.get(data.id) : undefined;
  const now = new Date().toISOString();

  const event = {
    ...existing,
    ...data,
    updated_at: now,
    rev: (existing?.rev || 0) + 1,
  };

  if (!event.id) event.id = uuidv4();
  if (!event.created_at) event.created_at = now;
  if (!event.notes) event.notes = '';
  if (event.locked === undefined) event.locked = true;

  await db.events.put(event);
}

async function deleteEvent(id: string): Promise<void> {
  await db.events.update(id, { deleted_at: new Date().toISOString() });
}

async function upsertBlock(data: any): Promise<void> {
  const existing = data.id ? await db.blocks.get(data.id) : undefined;
  const now = new Date().toISOString();

  const block = {
    ...existing,
    ...data,
    updated_at: now,
    rev: (existing?.rev || 0) + 1,
  };

  if (!block.id) block.id = uuidv4();
  if (!block.created_at) block.created_at = now;
  if (block.locked === undefined) block.locked = false;

  await db.blocks.put(block);
}

async function deleteBlock(id: string): Promise<void> {
  await db.blocks.update(id, { deleted_at: new Date().toISOString() });
}

async function updateProfile(data: any): Promise<void> {
  const existing = await db.profile.get('default');

  if (existing) {
    await db.profile.update('default', {
      ...data,
      updated_at: new Date().toISOString(),
      rev: existing.rev + 1,
    });
  }
}

export async function createOperation(
  type: OperationType,
  payload: any,
  source: OperationSource = OperationSource.USER_UI
): Promise<Operation> {
  const op: Operation = {
    op_id: uuidv4(),
    ts: new Date().toISOString(),
    source,
    type,
    payload,
  };

  // Store in oplog
  await db.oplog.add(op);

  // Apply immediately
  await applyOperation(op);

  return op;
}

export async function applyOperations(ops: Operation[] | any[]): Promise<void> {
  for (const op of ops) {
    // Convert simple operation format to full Operation type if needed
    let fullOp: Operation;
    if (!op.op_id || !op.ts) {
      fullOp = {
        op_id: uuidv4(),
        ts: new Date().toISOString(),
        source: op.source || OperationSource.AGENT,
        type: op.type,
        payload: op.payload,
      };
    } else {
      fullOp = op as Operation;
    }

    await db.oplog.add(fullOp);
    await applyOperation(fullOp);
  }
}
