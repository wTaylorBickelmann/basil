import { useState } from 'react';
import { useLiveQuery } from 'dexie-react-hooks';
import { db, OperationSource, OperationType } from '../lib/db';
import { createOperation } from '../lib/operations';
import { syncService } from '../lib/sync';
import '../styles/Goals.css';

function Goals() {
  const [newGoalName, setNewGoalName] = useState('');
  const [isAdding, setIsAdding] = useState(false);

  // Load active goals from IndexedDB
  const goals = useLiveQuery(
    () => db.goals.orderBy('created_at').reverse().toArray().then(all => all.filter(g => !g.deleted_at)),
    []
  ) || [];

  async function handleAddGoal(e: React.FormEvent) {
    e.preventDefault();
    if (!newGoalName.trim() || newGoalName.length > 500) return;

    setIsAdding(true);

    try {
      // createOperation handles both adding to oplog and applying the operation
      await createOperation(
        OperationType.UPSERT_GOAL,
        {
          name: newGoalName.trim(),
          description: '',
          active: true,
        },
        OperationSource.USER_UI
      );

      // Sync after creating goal
      await syncService.sync();

      setNewGoalName('');
    } catch (error) {
      console.error('Error creating goal:', error);
      alert('Failed to create goal');
    } finally {
      setIsAdding(false);
    }
  }

  async function handleDeleteGoal(goalId: string) {
    if (!window.confirm('Delete this goal?')) return;

    try {
      // createOperation handles both adding to oplog and applying the operation
      await createOperation(
        OperationType.DELETE_GOAL,
        { id: goalId },
        OperationSource.USER_UI
      );

      await syncService.sync();
    } catch (error) {
      console.error('Error deleting goal:', error);
      alert('Failed to delete goal');
    }
  }

  const charCount = newGoalName.length;
  const isOverLimit = charCount > 500;

  return (
    <div className="goals">
      <div className="goals-header">
        <h1>Goals</h1>
      </div>

      <form onSubmit={handleAddGoal} className="add-goal-form">
        <div className="input-wrapper">
          <input
            type="text"
            placeholder="Add a new goal..."
            value={newGoalName}
            onChange={(e) => setNewGoalName(e.target.value)}
            disabled={isAdding}
            className={`goal-input ${isOverLimit ? 'over-limit' : ''}`}
            maxLength={500}
          />
          <span className={`char-count ${isOverLimit ? 'over-limit' : ''}`}>
            {charCount}/500
          </span>
        </div>
        <button
          type="submit"
          disabled={isAdding || !newGoalName.trim() || isOverLimit}
          className="add-goal-button"
        >
          Add Goal
        </button>
      </form>

      <div className="goals-list">
        {goals.length === 0 ? (
          <div className="empty-state">
            <p>No goals yet. Add your first goal above!</p>
          </div>
        ) : (
          goals.map((goal) => (
            <div key={goal.id} className="goal-item">
              <div className="goal-content">
                <h3 className="goal-name">{goal.name}</h3>
                {goal.description && (
                  <p className="goal-description">{goal.description}</p>
                )}
                {goal.time_horizon && (
                  <span className="goal-horizon">{goal.time_horizon}</span>
                )}
              </div>
              <button
                onClick={() => handleDeleteGoal(goal.id)}
                className="delete-goal-button"
                title="Delete goal"
              >
                ✕
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default Goals;
