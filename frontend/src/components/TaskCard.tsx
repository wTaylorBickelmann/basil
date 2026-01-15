import { useDraggable } from '@dnd-kit/core';
import { Task } from '../lib/db';
import '../styles/TaskCard.css';

interface TaskCardProps {
  task: Task;
}

function TaskCard({ task }: TaskCardProps) {
  const { attributes, listeners, setNodeRef, transform } = useDraggable({
    id: task.id,
  });

  const style = transform
    ? {
        transform: `translate3d(${transform.x}px, ${transform.y}px, 0)`,
      }
    : undefined;

  const priorityColors: Record<number, string> = {
    0: 'var(--priority-low)',
    1: 'var(--priority-medium)',
    2: 'var(--priority-high)',
    3: 'var(--priority-critical)',
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      className="task-card"
    >
      <div
        className="task-priority-bar"
        style={{ backgroundColor: priorityColors[task.priority] }}
      />
      <div className="task-content">
        <h3 className="task-title">{task.title}</h3>
        {task.notes && <p className="task-notes">{task.notes}</p>}
        <div className="task-meta">
          {task.estimate_minutes && (
            <span className="task-estimate">{task.estimate_minutes}m</span>
          )}
          {task.tags.length > 0 && (
            <div className="task-tags">
              {task.tags.map((tag) => (
                <span key={tag} className="task-tag">
                  {tag}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default TaskCard;
