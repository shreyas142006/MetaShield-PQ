import type {
  AttackMode,
  AttackState,
  EvaluationReportBundle,
  LiveTelemetry,
  PreKeyBundle,
  PrivacyConfigResponse,
  UserSummary,
  WirePacketEvent,
} from './crypto/types';
import type { DefenseConfigId } from './crypto/privacy';

const envApiBase = (import.meta.env.VITE_API_BASE as string | undefined)?.trim().replace(/\/+$/, '') ?? '';
const envWsBase = (import.meta.env.VITE_WS_BASE as string | undefined)?.trim().replace(/\/+$/, '') ?? '';

export const API_BASE = envApiBase;

export function wsUrl(path: string): string {
  if (envWsBase) {
    return `${envWsBase}${path}`;
  }
  if (envApiBase) {
    const derived = envApiBase.replace(/^http:/i, 'ws:').replace(/^https:/i, 'wss:');
    return `${derived}${path}`;
  }
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}${path}`;
}

export async function registerUserBundle(bundle: PreKeyBundle): Promise<PreKeyBundle> {
  const res = await fetch(`${API_BASE}/api/users/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(bundle),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Failed to register pre-key bundle');
  }
  return res.json();
}

export async function fetchUsers(): Promise<UserSummary[]> {
  const res = await fetch(`${API_BASE}/api/users`);
  if (!res.ok) throw new Error('Failed to load users');
  return res.json();
}

export async function fetchUserBundle(username: string, requester: string): Promise<PreKeyBundle> {
  const res = await fetch(
    `${API_BASE}/api/users/${encodeURIComponent(username)}/bundle?requester=${encodeURIComponent(requester)}`,
  );
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Failed to fetch bundle for ${username}`);
  }
  return res.json();
}

export async function fetchPrivacyConfig(): Promise<PrivacyConfigResponse> {
  const res = await fetch(`${API_BASE}/api/privacy/config`);
  if (!res.ok) throw new Error('Failed to load privacy config');
  return res.json();
}

export async function setPrivacyConfig(configId: DefenseConfigId): Promise<PrivacyConfigResponse> {
  const res = await fetch(`${API_BASE}/api/privacy/config`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config_id: configId }),
  });
  if (!res.ok) throw new Error('Failed to update privacy config');
  return res.json();
}

export async function fetchLiveTelemetry(): Promise<LiveTelemetry> {
  const res = await fetch(`${API_BASE}/api/privacy/telemetry`);
  if (!res.ok) throw new Error('Failed to load telemetry');
  return res.json();
}

export async function fetchEvaluationReport(): Promise<EvaluationReportBundle> {
  const res = await fetch(`${API_BASE}/api/evaluation/report`);
  if (!res.ok) throw new Error('Failed to load evaluation report');
  return res.json();
}

export async function armAttack(mode: AttackMode, targetUser?: string): Promise<AttackState> {
  const res = await fetch(`${API_BASE}/api/attacks/arm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode, target_user: targetUser ?? null }),
  });
  if (!res.ok) throw new Error('Failed to arm attack');
  return res.json();
}

export async function triggerReplayAttack(eventId?: string): Promise<WirePacketEvent> {
  const res = await fetch(`${API_BASE}/api/attacks/replay`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ event_id: eventId ?? null }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Replay attack failed');
  }
  return res.json();
}

export async function clearWiretapEvents(): Promise<void> {
  await fetch(`${API_BASE}/api/wiretap/clear`, { method: 'POST' });
}

export async function resetRelayServer(): Promise<void> {
  await fetch(`${API_BASE}/api/reset`, { method: 'POST' });
}
