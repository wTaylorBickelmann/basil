import { Operation } from './db';

const API_URL = import.meta.env.VITE_API_URL || 'https://localhost:8000';

let authToken: string | null = null;

export function setAuthToken(token: string) {
  authToken = token;
  localStorage.setItem('auth_token', token);
}

export function getAuthToken(): string | null {
  if (!authToken) {
    authToken = localStorage.getItem('auth_token');
  }
  return authToken;
}

export function clearAuthToken() {
  authToken = null;
  localStorage.removeItem('auth_token');
}

async function fetchWithAuth(url: string, options: RequestInit = {}) {
  const token = getAuthToken();

  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_URL}${url}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    clearAuthToken();
    throw new Error('Unauthorized');
  }

  return response;
}

export interface SyncPushResponse {
  ack_ts: string;
  status: string;
}

export async function syncPush(ops: Operation[], deviceId: string): Promise<SyncPushResponse> {
  const response = await fetchWithAuth('/sync/push', {
    method: 'POST',
    body: JSON.stringify({ ops, device_id: deviceId }),
  });

  if (!response.ok) {
    throw new Error(`Sync failed: ${response.statusText}`);
  }

  return response.json();
}

export interface AssistantTurnResponse {
  reply_text: string;
  ops: Operation[];
  summary: string;
}

export async function assistantTurn(
  message: string,
  contextSnapshot: any,
  timezone: string,
  now?: string
): Promise<AssistantTurnResponse> {
  const response = await fetchWithAuth('/assistant/turn', {
    method: 'POST',
    body: JSON.stringify({
      message,
      context_snapshot: contextSnapshot,
      timezone,
      now,
    }),
  });

  if (!response.ok) {
    throw new Error(`Assistant request failed: ${response.statusText}`);
  }

  return response.json();
}

export interface STTResponse {
  transcript: string;
  confidence?: number;
  error?: string;
}

export async function speechToText(audioBlob: Blob, mimeType: string = 'audio/mp4'): Promise<STTResponse> {
  const formData = new FormData();
  formData.append('audio', audioBlob);
  formData.append('mime_type', mimeType);

  const token = getAuthToken();
  const response = await fetch(`${API_URL}/stt`, {
    method: 'POST',
    headers: token ? { 'Authorization': `Bearer ${token}` } : {},
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`STT request failed: ${response.statusText}`);
  }

  return response.json();
}

export async function subscribeToPush(deviceId: string, subscription: PushSubscriptionJSON) {
  const response = await fetchWithAuth('/push/subscribe', {
    method: 'POST',
    body: JSON.stringify({ device_id: deviceId, subscription }),
  });

  if (!response.ok) {
    throw new Error(`Push subscription failed: ${response.statusText}`);
  }

  return response.json();
}

export async function unsubscribeFromPush(deviceId: string) {
  const response = await fetchWithAuth('/push/unsubscribe', {
    method: 'POST',
    body: JSON.stringify({ device_id: deviceId }),
  });

  if (!response.ok) {
    throw new Error(`Push unsubscribe failed: ${response.statusText}`);
  }

  return response.json();
}

export async function testPush(deviceId: string) {
  const response = await fetchWithAuth('/push/test', {
    method: 'POST',
    body: JSON.stringify({ device_id: deviceId }),
  });

  if (!response.ok) {
    throw new Error(`Push test failed: ${response.statusText}`);
  }

  return response.json();
}
