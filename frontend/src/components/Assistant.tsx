import { useState, useRef, useEffect } from 'react';
import { useLiveQuery } from 'dexie-react-hooks';
import { db, OperationSource, ChatMessage } from '../lib/db';
import { assistantTurn, speechToText } from '../lib/api';
import { applyOperations } from '../lib/operations';
import { syncService } from '../lib/sync';
import '../styles/Assistant.css';

function Assistant() {
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const profile = useLiveQuery(() => db.profile.get('default'));

  // Load messages from IndexedDB - they persist across tab switches!
  const messages = useLiveQuery(
    () => db.chatMessages.orderBy('timestamp').toArray(),
    []
  ) || [];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    await sendMessage(input.trim());
    setInput('');
  }

  async function sendMessage(text: string) {
    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };

    // Save user message to IndexedDB
    await db.chatMessages.add(userMessage);

    setIsLoading(true);

    try {
      // Build context snapshot
      const tasks = await db.tasks.toArray().then(all => all.filter(t => !t.deleted_at));
      const goals = await db.goals.toArray().then(all => all.filter(g => !g.deleted_at));
      const events = await db.events.toArray().then(all => all.filter(e => !e.deleted_at));
      const blocks = await db.blocks.toArray().then(all => all.filter(b => !b.deleted_at));

      const contextSnapshot = {
        tasks,
        goals,
        events,
        blocks,
        profile,
      };

      const response = await assistantTurn(
        text,
        contextSnapshot,
        profile?.timezone || 'UTC'
      );

      // Apply operations
      if (response.ops.length > 0) {
        // Mark ops as from assistant
        const assistantOps = response.ops.map((op) => ({
          ...op,
          source: OperationSource.ASSISTANT,
        }));
        await applyOperations(assistantOps);

        // Sync after assistant turn
        await syncService.sync();
      }

      const assistantMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: response.reply_text,
        summary: response.summary,
        timestamp: new Date().toISOString(),
      };

      // Save assistant message to IndexedDB
      await db.chatMessages.add(assistantMessage);
    } catch (error) {
      console.error('Assistant error:', error);
      const errorMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: `Sorry, I encountered an error: ${error instanceof Error ? error.message : 'Unknown error'}`,
        timestamp: new Date().toISOString(),
      };
      // Save error message to IndexedDB
      await db.chatMessages.add(errorMessage);
    } finally {
      setIsLoading(false);
    }
  }

  async function startRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);

      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/mp4' });
        stream.getTracks().forEach((track) => track.stop());

        // Transcribe
        setIsLoading(true);
        try {
          const result = await speechToText(audioBlob, 'audio/mp4');
          if (result.transcript) {
            await sendMessage(result.transcript);
          } else if (result.error) {
            console.error('STT error:', result.error);
          }
        } catch (error) {
          console.error('Transcription failed:', error);
        } finally {
          setIsLoading(false);
        }
      };

      mediaRecorder.start();
      setIsRecording(true);
    } catch (error) {
      console.error('Failed to start recording:', error);
      alert('Microphone access denied or not available');
    }
  }

  function stopRecording() {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
  }

  async function clearChat() {
    if (window.confirm('Clear all chat history? This cannot be undone.')) {
      await db.chatMessages.clear();
    }
  }

  return (
    <div className="assistant">
      <div className="assistant-header">
        <h1>Assistant</h1>
        {messages.length > 0 && (
          <button onClick={clearChat} className="clear-chat-button">
            Clear Chat
          </button>
        )}
      </div>

      <div className="messages">
        {messages.map((msg) => (
          <div key={msg.id} className={`message ${msg.role}`}>
            <div className="message-content">{msg.content}</div>
            {msg.summary && (
              <details className="message-summary">
                <summary>Changes applied</summary>
                <p>{msg.summary}</p>
              </details>
            )}
          </div>
        ))}
        {isLoading && (
          <div className="message assistant">
            <div className="message-content loading">Thinking...</div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} className="assistant-input">
        <input
          type="text"
          placeholder="Ask me anything..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={isLoading || isRecording}
          className="text-input"
        />
        <button
          type="button"
          onClick={isRecording ? stopRecording : startRecording}
          className={`mic-button ${isRecording ? 'recording' : ''}`}
          disabled={isLoading}
        >
          {isRecording ? '⏹' : '🎤'}
        </button>
        <button type="submit" disabled={isLoading || isRecording} className="send-button">
          Send
        </button>
      </form>
    </div>
  );
}

export default Assistant;
