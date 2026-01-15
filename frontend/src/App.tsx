import { useEffect, useState } from 'react';
import { initializeDefaultProfile } from './lib/db';
import { syncService } from './lib/sync';
import { getAuthToken, setAuthToken } from './lib/api';
import Board from './components/Board';
import Calendar from './components/Calendar';
import Assistant from './components/Assistant';
import VoiceAssistant from './components/VoiceAssistant';
import Goals from './components/Goals';
import './styles/App.css';

type View = 'board' | 'calendar' | 'goals' | 'assistant' | 'voice';

function App() {
  const [view, setView] = useState<View>('board');
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [authInput, setAuthInput] = useState('');

  useEffect(() => {
    const token = getAuthToken();
    if (token) {
      setIsAuthenticated(true);
      initializeApp();
    }
  }, []);

  async function initializeApp() {
    await initializeDefaultProfile();
    syncService.setupSyncTriggers();
  }

  function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    if (authInput.trim()) {
      setAuthToken(authInput.trim());
      setIsAuthenticated(true);
      initializeApp();
    }
  }

  if (!isAuthenticated) {
    return (
      <div className="auth-screen">
        <div className="auth-container">
          <h1>Basil</h1>
          <p>Personal AI Scheduler</p>
          <form onSubmit={handleAuth}>
            <input
              type="password"
              placeholder="Enter authentication secret"
              value={authInput}
              onChange={(e) => setAuthInput(e.target.value)}
              className="auth-input"
            />
            <button type="submit" className="auth-button">
              Continue
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <main className="app-main">
        {view === 'board' && <Board />}
        {view === 'calendar' && <Calendar />}
        {view === 'goals' && <Goals />}
        {view === 'assistant' && <Assistant />}
        {view === 'voice' && <VoiceAssistant />}
      </main>

      <nav className="bottom-nav">
        <button
          className={view === 'board' ? 'active' : ''}
          onClick={() => setView('board')}
        >
          Board
        </button>
        <button
          className={view === 'calendar' ? 'active' : ''}
          onClick={() => setView('calendar')}
        >
          Calendar
        </button>
        <button
          className={view === 'goals' ? 'active' : ''}
          onClick={() => setView('goals')}
        >
          Goals
        </button>
        <button
          className={view === 'assistant' ? 'active' : ''}
          onClick={() => setView('assistant')}
        >
          Chat
        </button>
        <button
          className={view === 'voice' ? 'active' : ''}
          onClick={() => setView('voice')}
        >
          Voice
        </button>
      </nav>
    </div>
  );
}

export default App;
