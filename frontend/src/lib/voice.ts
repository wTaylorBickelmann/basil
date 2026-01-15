import { getAuthToken } from './api';
import { db } from './db';
import { applyOperations } from './operations';

// Voice logging system - all logs are prefixed and can be filtered
const voiceLogs: string[] = [];
const MAX_LOGS = 500; // Keep last 500 logs

function voiceLog(message: string) {
  const timestamp = new Date().toISOString();
  const logMessage = `[${timestamp}] ${message}`;
  console.log(logMessage);

  // Store in array for easy retrieval
  voiceLogs.push(logMessage);
  if (voiceLogs.length > MAX_LOGS) {
    voiceLogs.shift(); // Remove oldest
  }
}

// Export function to get all logs as text
(window as any).getVoiceLogs = () => {
  return voiceLogs.join('\n');
};

// Export function to download logs
(window as any).downloadVoiceLogs = () => {
  const blob = new Blob([voiceLogs.join('\n')], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `voice-logs-${new Date().toISOString()}.txt`;
  a.click();
  URL.revokeObjectURL(url);
};

voiceLog('[VOICE] voice.ts module loaded');
console.log('[VOICE] 💡 Tip: Run getVoiceLogs() or downloadVoiceLogs() in console to export logs');

export class VoiceService {
  private ws: WebSocket | null = null;
  private mediaStream: MediaStream | null = null;
  private audioContext: AudioContext | null = null;
  private processor: ScriptProcessorNode | null = null;
  private playbackContext: AudioContext | null = null;
  private playbackQueue: Blob[] = [];
  private isPlaying = false;
  private currentSource: AudioBufferSourceNode | null = null;

  constructor(
    private onResponse: (text: string) => void,
    private onError: (error: string) => void,
    private onStatus: (status: string) => void
  ) {
    voiceLog('[VOICE] VoiceService constructor called');
  }

  async connect() {
    voiceLog('[VOICE] Connect method called - voice.ts file loaded!');
    const token = getAuthToken();
    if (!token) {
      this.onError('Not authenticated');
      return;
    }

    // Connect to WebSocket
    const wsUrl = `ws://127.0.0.1:8000/voice/live`;
    voiceLog('[VOICE] Creating WebSocket connection to: ' + wsUrl);
    this.ws = new WebSocket(wsUrl);

    // Set binary type to 'blob' so we receive Blob objects instead of ArrayBuffers
    this.ws.binaryType = 'blob';

    this.ws.onopen = async () => {
      voiceLog('[VOICE] WebSocket OPEN event fired');
      voiceLog('[VOICE] WebSocket readyState: ' + this.ws?.readyState);
      this.onStatus('Connected to voice agent');

      // Test binary sending - send a small test audio chunk
      voiceLog('[VOICE] Sending test binary message...');
      const testData = new Int16Array(100);
      this.ws!.send(testData.buffer);
      voiceLog('[VOICE] Test binary message sent (200 bytes)');

      // Send context snapshot on connection
      voiceLog('[VOICE] Sending context snapshot...');
      await this.sendContextSnapshot();
      voiceLog('[VOICE] Context snapshot sent');

      voiceLog('[VOICE] About to call startAudioCapture()...');
      this.startAudioCapture();
    };

    this.ws.onmessage = async (event) => {
      // Handle JSON messages (status, errors, operations)
      if (typeof event.data === 'string') {
        try {
          const data = JSON.parse(event.data);

          if (data.type === 'response') {
            this.onResponse(data.text);
          } else if (data.type === 'status') {
            this.onStatus(data.message);
          } else if (data.type === 'error') {
            this.onError(data.message);
          } else if (data.type === 'operations') {
            // Handle operations from voice assistant
            await this.handleOperations(data.operations);
          }
        } catch (e) {
          console.error('Failed to parse message:', e);
        }
      }
      // Handle binary audio from Gemini
      else if (event.data instanceof Blob) {
        voiceLog(`[VOICE] Received audio blob: ${event.data.size} bytes`);
        await this.playAudioBlob(event.data);
      }
    };

    this.ws.onerror = (error) => {
      this.onError('WebSocket error');
      voiceLog('[VOICE] WebSocket error: ' + error);
    };

    this.ws.onclose = () => {
      this.onStatus('Disconnected');
      voiceLog('[VOICE] WebSocket closed');
      this.stopAudioCapture();
    };
  }

  async startAudioCapture() {
    try {
      voiceLog('[VOICE] Requesting microphone access...');
      // Get microphone access
      this.mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      voiceLog('[VOICE] Microphone access granted');

      // Create audio context
      this.audioContext = new AudioContext({ sampleRate: 16000 });
      voiceLog(`[VOICE] Created AudioContext, state: ${this.audioContext.state}`);
      const source = this.audioContext.createMediaStreamSource(this.mediaStream);
      voiceLog('[VOICE] Created MediaStreamSource');

      // Create processor for audio chunks
      const bufferSize = 4096;
      this.processor = this.audioContext.createScriptProcessor(bufferSize, 1, 1);
      voiceLog('[VOICE] Created ScriptProcessorNode');

      let chunksSent = 0;
      let callbackCalled = 0;
      this.processor.onaudioprocess = (event) => {
        callbackCalled++;
        if (callbackCalled === 1) {
          voiceLog(`[VOICE] onaudioprocess callback fired! WS state: ${this.ws?.readyState}, WS.OPEN: ${WebSocket.OPEN}`);
        }

        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
          const audioData = event.inputBuffer.getChannelData(0);

          // Convert Float32Array to Int16Array for transmission
          const int16Data = new Int16Array(audioData.length);
          for (let i = 0; i < audioData.length; i++) {
            const s = Math.max(-1, Math.min(1, audioData[i]));
            int16Data[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
          }

          // Send audio chunk
          chunksSent++;
          if (chunksSent === 1 || chunksSent % 10 === 0) {
            voiceLog(`[VOICE] Sent ${chunksSent} audio chunks to server (${int16Data.buffer.byteLength} bytes each)`);
          }
          this.ws.send(int16Data.buffer);
        } else {
          if (callbackCalled % 100 === 0) {
            voiceLog(`[VOICE] Cannot send audio - WS not ready. State: ${this.ws?.readyState}`);
          }
        }
      };

      voiceLog('[VOICE] Connecting audio nodes...');
      source.connect(this.processor);
      this.processor.connect(this.audioContext.destination);
      voiceLog('[VOICE] Audio nodes connected');

      this.onStatus('Listening...');
      voiceLog('[VOICE] Audio capture started successfully');
    } catch (error) {
      this.onError('Failed to access microphone');
      voiceLog('[VOICE] Microphone error: ' + error);
    }
  }

  stopAudioCapture() {
    if (this.processor) {
      this.processor.disconnect();
      this.processor = null;
    }

    if (this.audioContext) {
      this.audioContext.close();
      this.audioContext = null;
    }

    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach(track => track.stop());
      this.mediaStream = null;
    }
  }

  sendText(message: string) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({
        type: 'text',
        message
      }));
    }
  }

  async sendContextSnapshot() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return;
    }

    try {
      // Gather current data from IndexedDB
      const tasks = await db.tasks.toArray().then(all => all.filter(t => !t.deleted_at));
      const goals = await db.goals.toArray().then(all => all.filter(g => !g.deleted_at));
      const events = await db.events.toArray().then(all => all.filter(e => !e.deleted_at));
      const blocks = await db.blocks.toArray().then(all => all.filter(b => !b.deleted_at));

      // Send context snapshot to backend
      this.ws.send(JSON.stringify({
        type: 'context',
        data: {
          tasks,
          goals,
          events,
          blocks
        }
      }));
    } catch (error) {
      console.error('Error sending context snapshot:', error);
    }
  }

  async handleOperations(operations: any[]) {
    try {
      // Apply operations to local database
      await applyOperations(operations);

      this.onStatus('Task updated');
    } catch (error) {
      console.error('Error applying operations:', error);
      this.onError('Failed to apply changes');
    }
  }

  private createWavHeader(pcmData: ArrayBuffer, sampleRate: number): ArrayBuffer {
    const numChannels = 1; // Mono
    const bitsPerSample = 16;
    const byteRate = sampleRate * numChannels * bitsPerSample / 8;
    const blockAlign = numChannels * bitsPerSample / 8;
    const dataSize = pcmData.byteLength;

    const header = new ArrayBuffer(44);
    const view = new DataView(header);

    // "RIFF" chunk descriptor
    view.setUint32(0, 0x52494646, false); // "RIFF"
    view.setUint32(4, 36 + dataSize, true); // File size - 8
    view.setUint32(8, 0x57415645, false); // "WAVE"

    // "fmt " sub-chunk
    view.setUint32(12, 0x666d7420, false); // "fmt "
    view.setUint32(16, 16, true); // Subchunk1Size (16 for PCM)
    view.setUint16(20, 1, true); // AudioFormat (1 for PCM)
    view.setUint16(22, numChannels, true); // NumChannels
    view.setUint32(24, sampleRate, true); // SampleRate
    view.setUint32(28, byteRate, true); // ByteRate
    view.setUint16(32, blockAlign, true); // BlockAlign
    view.setUint16(34, bitsPerSample, true); // BitsPerSample

    // "data" sub-chunk
    view.setUint32(36, 0x64617461, false); // "data"
    view.setUint32(40, dataSize, true); // Subchunk2Size

    return header;
  }

  async playAudioBlob(blob: Blob) {
    voiceLog(`[VOICE] playAudioBlob called with ${blob.size} bytes, queue length: ${this.playbackQueue.length}, isPlaying: ${this.isPlaying}`);
    // Add to queue
    this.playbackQueue.push(blob);

    // If not already playing, start processing queue
    if (!this.isPlaying) {
      voiceLog('[VOICE] Starting playback queue processing');
      await this.processPlaybackQueue();
    } else {
      voiceLog('[VOICE] Already playing, blob added to queue');
    }
  }

  private async processPlaybackQueue() {
    if (this.isPlaying || this.playbackQueue.length === 0) {
      return;
    }

    this.isPlaying = true;

    while (this.playbackQueue.length > 0) {
      const blob = this.playbackQueue.shift();
      if (!blob) break;

      try {
        await this.playAudioChunk(blob);
      } catch (error) {
        console.error('Error playing audio chunk:', error);
      }
    }

    this.isPlaying = false;
  }

  private async playAudioChunk(blob: Blob): Promise<void> {
    return new Promise(async (resolve, reject) => {
      try {
        voiceLog(`[VOICE] playAudioChunk: Processing ${blob.size} bytes`);

        if (!this.playbackContext) {
          // 24kHz is Gemini's output sample rate
          this.playbackContext = new AudioContext({ sampleRate: 24000 });
          voiceLog('[VOICE] Created AudioContext with 24kHz sample rate');
        }

        // Convert blob to ArrayBuffer (raw PCM data)
        const pcmData = await blob.arrayBuffer();
        voiceLog(`[VOICE] Converted to ArrayBuffer: ${pcmData.byteLength} bytes`);

        // Create WAV header for the PCM data
        const wavHeader = this.createWavHeader(pcmData, 24000);
        voiceLog(`[VOICE] Created WAV header: ${wavHeader.byteLength} bytes`);

        // Combine header and PCM data
        const wavBuffer = new Uint8Array(wavHeader.byteLength + pcmData.byteLength);
        wavBuffer.set(new Uint8Array(wavHeader), 0);
        wavBuffer.set(new Uint8Array(pcmData), wavHeader.byteLength);
        voiceLog(`[VOICE] Combined WAV buffer: ${wavBuffer.byteLength} bytes`);

        // Decode the WAV audio
        voiceLog('[VOICE] Decoding audio data...');
        const audioBuffer = await this.playbackContext.decodeAudioData(wavBuffer.buffer);
        voiceLog(`[VOICE] Decoded audio: ${audioBuffer.duration} seconds, ${audioBuffer.numberOfChannels} channels`);

        // Play the audio
        this.currentSource = this.playbackContext.createBufferSource();
        this.currentSource.buffer = audioBuffer;
        this.currentSource.connect(this.playbackContext.destination);

        this.currentSource.onended = () => {
          voiceLog('[VOICE] Audio chunk playback ended');
          this.currentSource = null;
          resolve();
        };

        voiceLog('[VOICE] Starting audio playback...');
        this.currentSource.start(0);
      } catch (error) {
        voiceLog('[VOICE] Error in playAudioChunk: ' + error);
        reject(error);
      }
    });
  }

  disconnect() {
    this.stopAudioCapture();

    // Stop current playback
    if (this.currentSource) {
      this.currentSource.stop();
      this.currentSource = null;
    }

    // Clear queue
    this.playbackQueue = [];
    this.isPlaying = false;

    if (this.playbackContext) {
      this.playbackContext.close();
      this.playbackContext = null;
    }

    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }
}
