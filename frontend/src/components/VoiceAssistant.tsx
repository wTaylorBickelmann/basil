import { useState, useEffect, useRef } from 'react';
import { VoiceService } from '../lib/voice';
import '../styles/Assistant.css';

interface Message {
  id: string;
  role: 'user' | 'assistant' | 'status';
  content: string;
  timestamp: string;
}

function VoiceAssistant() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [status, setStatus] = useState('');
  const voiceServiceRef = useRef<VoiceService | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    return () => {
      // Cleanup on unmount
      if (voiceServiceRef.current) {
        voiceServiceRef.current.disconnect();
      }
    };
  }, []);

  function addMessage(role: Message['role'], content: string) {
    setMessages(prev => [...prev, {
      id: crypto.randomUUID(),
      role,
      content,
      timestamp: new Date().toISOString()
    }]);
  }

  async function handleConnect() {
    const voiceService = new VoiceService(
      // onResponse
      (text) => {
        addMessage('assistant', text);
      },
      // onError
      (error) => {
        addMessage('status', `Error: ${error}`);
        setIsConnected(false);
      },
      // onStatus
      (statusMsg) => {
        setStatus(statusMsg);
        if (statusMsg === 'Connected to voice agent') {
          setIsConnected(true);
        } else if (statusMsg === 'Disconnected') {
          setIsConnected(false);
        }
      }
    );

    voiceServiceRef.current = voiceService;
    await voiceService.connect();
  }

  function handleDisconnect() {
    if (voiceServiceRef.current) {
      voiceServiceRef.current.disconnect();
      voiceServiceRef.current = null;
    }
    setIsConnected(false);
    setStatus('');
  }

  return (
    <div className="assistant">
      <div className="assistant-header">
        <h1>Voice Assistant</h1>
        <div className="voice-controls">
          {!isConnected ? (
            <button onClick={handleConnect} className="connect-button">
              Start Voice Session
            </button>
          ) : (
            <button onClick={handleDisconnect} className="disconnect-button">
              End Session
            </button>
          )}
          {status && <span className="status-text">{status}</span>}
        </div>
      </div>

      <div className="messages">
        {messages.map((msg) => (
          <div key={msg.id} className={`message ${msg.role}`}>
            <div className="message-content">{msg.content}</div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {!isConnected && messages.length === 0 && (
        <div className="empty-state">
          <p>Click "Start Voice Session" to begin talking with Basil</p>
          <p className="hint">Make sure to allow microphone access when prompted</p>
          <p className="hint">Basil will speak back to you using native audio</p>
        </div>
      )}

      {isConnected && (
        <div className="voice-active-indicator">
          <div className="pulse-ring"></div>
          <p>🎤 Voice session active - speak naturally</p>
          <p className="hint">Basil is listening and will respond with voice</p>
        </div>
      )}
    </div>
  );
}

export default VoiceAssistant;
