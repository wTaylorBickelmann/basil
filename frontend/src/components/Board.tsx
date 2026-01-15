import { useState } from 'react';
import { useLiveQuery } from 'dexie-react-hooks';
import { DndContext, DragEndEvent, closestCenter, useDroppable } from '@dnd-kit/core';
import { db, Task, TaskStatus } from '../lib/db';
import { createOperation, OperationType } from '../lib/operations';
import TaskCard from './TaskCard';
import '../styles/Board.css';

function DroppableColumn({ status, children }: { status: TaskStatus; children: React.ReactNode }) {
  const { setNodeRef } = useDroppable({ id: status });
  return <div ref={setNodeRef} className="column-content">{children}</div>;
}

const columns: TaskStatus[] = [
  TaskStatus.INBOX,
  TaskStatus.NEXT,
  TaskStatus.SCHEDULED,
  TaskStatus.WAITING,
  TaskStatus.SOMEDAY,
  TaskStatus.DONE,
];

function Board() {
  const [newTaskTitle, setNewTaskTitle] = useState('');

  const tasks = useLiveQuery(
    () => db.tasks.toArray().then(all => all.filter(t => !t.deleted_at)),
    []
  );

  const tasksByColumn = columns.reduce((acc, status) => {
    acc[status] = tasks?.filter((t) => t.status === status) || [];
    return acc;
  }, {} as Record<TaskStatus, Task[]>);

  async function handleCreateTask(e: React.FormEvent) {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;

    await createOperation(OperationType.UPSERT_TASK, {
      title: newTaskTitle.trim(),
      status: TaskStatus.INBOX,
    });

    setNewTaskTitle('');
  }

  async function handleDragEnd(event: DragEndEvent) {
    const { active, over } = event;

    if (!over) return;

    const taskId = active.id as string;
    const newStatus = over.id as TaskStatus;

    await createOperation(OperationType.UPSERT_TASK, {
      id: taskId,
      status: newStatus,
    });
  }

  return (
    <div className="board">
      <div className="board-header">
        <h1>Tasks</h1>
        <form onSubmit={handleCreateTask} className="quick-add">
          <input
            type="text"
            placeholder="Add a task..."
            value={newTaskTitle}
            onChange={(e) => setNewTaskTitle(e.target.value)}
            className="quick-add-input"
          />
          <button type="submit" className="quick-add-button">
            +
          </button>
        </form>
      </div>

      <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
        <div className="board-columns">
          {columns.map((status) => (
            <div key={status} className="board-column">
              <div className="column-header">
                <h2>{status}</h2>
                <span className="task-count">{tasksByColumn[status].length}</span>
              </div>
              <DroppableColumn status={status}>
                {tasksByColumn[status].map((task) => (
                  <TaskCard key={task.id} task={task} />
                ))}
              </DroppableColumn>
            </div>
          ))}
        </div>
      </DndContext>
    </div>
  );
}

export default Board;
