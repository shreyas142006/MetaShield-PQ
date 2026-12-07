import { fetchUserBundle, registerUserBundle, wsUrl } from '../api';
import { type LocalIdentity, exportPublicPreKeyBundle, generateLocalIdentity, verifyRemotePreKeyBundle } from './pqxdh';
import {
  ReplayAttackError,
  SignatureVerificationError,
  TamperDetectedError,
  fromBase64,
  randomId,
} from './primitives';
import {
  DEFENSE_CONFIGS,
  type DefenseConfigId,
  type SealedEnvelope,
  padPayload,
  sealEnvelope,
  unpadPayload,
  unsealEnvelope,
} from './privacy';
import { DoubleRatchetSession } from './ratchet';
import type { EncryptedEnvelope, EnvelopeType, PreKeyBundle, RatchetSnapshot } from './types';

export interface ChatMessageItem {
  id: string;
  sender: string;
  recipient: string;
  text: string;
  timestamp: number;
  direction: 'outgoing' | 'incoming' | 'security_alert';
  envelopeType?: EnvelopeType;
  msgNum?: number;
  pqCiphertextBytes?: number;
  sealed?: boolean;
  defenseConfig?: DefenseConfigId;
  alertKind?: 'tamper' | 'replay' | 'mitm';
  alertDetail?: string;
}

export interface ClientStateSnapshot {
  username: string;
  fingerprint: string;
  connected: boolean;
  chaffSent: number;
  chaffDropped: number;
  messages: ChatMessageItem[];
  sessions: Record<string, RatchetSnapshot>;
}

type Listener = (state: ClientStateSnapshot) => void;

/**
 * Zero-Trust MetaShield-PQ Client holding private keys exclusively in browser memory.
 * Supports Hybrid PQXDH, Double Ratchet, Padmé / Fixed-Cell padding, PQ Sealed Sender,
 * and decoy Poisson chaff packets.
 */
export class AegisClient {
  readonly identity: LocalIdentity;
  private ws: WebSocket | null = null;
  private connected = false;
  private sessions = new Map<string, DoubleRatchetSession>();
  private peerBundles = new Map<string, PreKeyBundle>();
  private messages: ChatMessageItem[] = [];
  private listeners = new Set<Listener>();
  private chaffSent = 0;
  private chaffDropped = 0;

  constructor(username: string) {
    this.identity = generateLocalIdentity(username);
  }

  subscribe(fn: Listener): () => void {
    this.listeners.add(fn);
    fn(this.getState());
    return () => this.listeners.delete(fn);
  }

  private emit() {
    const snap = this.getState();
    for (const fn of this.listeners) fn(snap);
  }

  getState(): ClientStateSnapshot {
    const sessionsObj: Record<string, RatchetSnapshot> = {};
    for (const [peer, sess] of this.sessions.entries()) {
      sessionsObj[peer] = sess.getSnapshot();
    }
    return {
      username: this.identity.username,
      fingerprint: this.identity.fingerprint,
      connected: this.connected,
      chaffSent: this.chaffSent,
      chaffDropped: this.chaffDropped,
      messages: [...this.messages],
      sessions: sessionsObj,
    };
  }

  async connect(): Promise<void> {
    const bundle = exportPublicPreKeyBundle(this.identity);
    await registerUserBundle(bundle);

    await new Promise<void>((resolve, reject) => {
      const socket = new WebSocket(wsUrl(`/ws/chat/${encodeURIComponent(this.identity.username)}`));
      this.ws = socket;

      socket.onopen = () => {
        this.connected = true;
        this.emit();
        resolve();
      };

      socket.onerror = () => {
        if (!this.connected) reject(new Error(`WebSocket connection failed for ${this.identity.username}`));
      };

      socket.onclose = () => {
        this.connected = false;
        this.emit();
      };

      socket.onmessage = (ev) => {
        try {
          const frame = JSON.parse(ev.data);
          if (frame.type === 'envelope') {
            void this.handleIncomingEnvelope(frame.payload as EncryptedEnvelope, false);
          } else if (frame.type === 'sealed_envelope') {
            void this.handleIncomingSealedEnvelope(frame.payload as SealedEnvelope);
          }
        } catch {
          // Ignore malformed non-JSON control frames
        }
      };
    });
  }

  disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.connected = false;
    this.emit();
  }

  async fetchAndCachePeerBundle(peerUsername: string, forceRefresh = false): Promise<PreKeyBundle> {
    const cached = this.peerBundles.get(peerUsername);
    if (cached && !forceRefresh) return cached;
    const peerBundle = await fetchUserBundle(peerUsername, this.identity.username);
    verifyRemotePreKeyBundle(peerBundle);
    this.peerBundles.set(peerUsername, peerBundle);
    return peerBundle;
  }

  /** Fetch & verify a peer's Pre-Key Bundle (used on first send or MITM verification test). */
  async establishSession(peerUsername: string, forceNew = false): Promise<DoubleRatchetSession> {
    const existing = this.sessions.get(peerUsername);
    if (existing && !forceNew) return existing;

    const peerBundle = await fetchUserBundle(peerUsername, this.identity.username);
    try {
      const session = DoubleRatchetSession.initiate(this.identity, peerBundle);
      this.peerBundles.set(peerUsername, peerBundle);
      this.sessions.set(peerUsername, session);
      this.emit();
      return session;
    } catch (err) {
      if (err instanceof SignatureVerificationError) {
        this.messages.push({
          id: randomId(10),
          sender: 'MetaShield-PQ Security Guard',
          recipient: this.identity.username,
          text: `MITM Pre-Key Substitution Blocked for ${peerUsername}!`,
          timestamp: Date.now(),
          direction: 'security_alert',
          alertKind: 'mitm',
          alertDetail:
            'Local Ed25519 signature check failed on the downloaded ML-KEM-768 public key. Session establishment was aborted before any secret was encapsulated.',
        });
        this.emit();
      }
      throw err;
    }
  }

  /** Emit a cryptographically indistinguishable PQ Sealed Chaff packet (Config C/D/E cover traffic). */
  async sendChaffPacket(peerUsername: string, defenseConfig: DefenseConfigId = 'E'): Promise<void> {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    const cfg = DEFENSE_CONFIGS[defenseConfig];
    const peerBundle = await this.fetchAndCachePeerBundle(peerUsername);
    const sealed = await sealEnvelope({
      innerEnvelope: null,
      recipient: peerUsername,
      recipientSpkDhPub: fromBase64(peerBundle.signed_prekey_dh_pub),
      recipientSpkPqPub: fromBase64(peerBundle.signed_prekey_pq_pub),
      isChaff: true,
      paddingMode: cfg.paddingMode === 'none' ? 'fixed_cell' : cfg.paddingMode,
      fixedCellBytes: cfg.fixedCellBytes || 4096,
    });
    this.ws.send(JSON.stringify({ type: 'sealed_envelope', payload: sealed }));
    this.chaffSent += 1;
    this.emit();
  }

  async sendMessage(
    peerUsername: string,
    plaintext: string,
    options?: { triggerPqRekey?: boolean; defenseConfig?: DefenseConfigId },
  ): Promise<void> {
    const trimmed = plaintext.trim();
    if (!trimmed) return;
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      throw new Error('Not connected to Zero-Knowledge Relay');
    }

    const defenseId: DefenseConfigId = options?.defenseConfig ?? 'A';
    const cfg = DEFENSE_CONFIGS[defenseId];
    const session = await this.establishSession(peerUsername);

    // Apply Padmé padding to plaintext payload for non-sealed Padmé configs (B, D)
    let encodedPlaintext = trimmed;
    if (!cfg.sealedSender && cfg.paddingMode !== 'none') {
      const paddedBytes = padPayload(new TextEncoder().encode(trimmed), cfg.paddingMode, 128, 512);
      // Tag padded plaintext with sentinel so receiver unpads transparently
      encodedPlaintext = `__PADME__:${btoa(String.fromCharCode(...paddedBytes))}`;
    }

    const envelope = await session.encrypt(encodedPlaintext, {
      triggerPqRekey: options?.triggerPqRekey,
    });

    if (cfg.sealedSender) {
      const peerBundle = await this.fetchAndCachePeerBundle(peerUsername);
      const sealed = await sealEnvelope({
        innerEnvelope: envelope,
        recipient: peerUsername,
        recipientSpkDhPub: fromBase64(peerBundle.signed_prekey_dh_pub),
        recipientSpkPqPub: fromBase64(peerBundle.signed_prekey_pq_pub),
        isChaff: false,
        paddingMode: cfg.paddingMode,
        fixedCellBytes: cfg.fixedCellBytes || 4096,
      });
      this.ws.send(JSON.stringify({ type: 'sealed_envelope', payload: sealed }));
    } else {
      this.ws.send(JSON.stringify({ type: 'envelope', payload: envelope }));
    }

    this.messages.push({
      id: envelope.id,
      sender: this.identity.username,
      recipient: peerUsername,
      text: trimmed,
      timestamp: Date.now(),
      direction: 'outgoing',
      envelopeType: envelope.envelope_type,
      msgNum: envelope.header.msg_num,
      pqCiphertextBytes: cfg.sealedSender || envelope.handshake?.pq_ciphertext ? 1088 : 0,
      sealed: cfg.sealedSender,
      defenseConfig: defenseId,
    });
    this.emit();
  }

  private async handleIncomingSealedEnvelope(sealed: SealedEnvelope): Promise<void> {
    try {
      const { isChaff, envelope } = await unsealEnvelope(this.identity, sealed);
      if (isChaff || !envelope) {
        this.chaffDropped += 1;
        this.emit();
        return;
      }
      await this.handleIncomingEnvelope(envelope, true);
    } catch (err) {
      this.messages.push({
        id: randomId(10),
        sender: 'MetaShield-PQ Security Guard',
        recipient: this.identity.username,
        text: 'In-Transit Tampering Defeated (PQ Sealed Sender Shell)',
        timestamp: Date.now(),
        direction: 'security_alert',
        alertKind: 'tamper',
        alertDetail:
          err instanceof Error
            ? err.message
            : 'Outer Sealed Sender AES-256-GCM tag failed; envelope rejected before reaching Double Ratchet.',
      });
      this.emit();
    }
  }

  private async handleIncomingEnvelope(envelope: EncryptedEnvelope, wasSealed: boolean): Promise<void> {
    const peer = envelope.sender;
    let session = this.sessions.get(peer);

    try {
      let plaintext: string;
      if (!session || (envelope.envelope_type === 'handshake_message' && session.sessionId !== envelope.session_id)) {
        const accepted = await DoubleRatchetSession.acceptFromEnvelope(this.identity, envelope);
        session = accepted.session;
        plaintext = accepted.plaintext;
        this.sessions.set(peer, session);
      } else {
        plaintext = await session.decrypt(envelope);
      }

      if (plaintext.startsWith('__PADME__:')) {
        const raw = fromBase64(plaintext.slice('__PADME__:'.length));
        plaintext = new TextDecoder().decode(unpadPayload(raw, 'padme'));
      }

      this.messages.push({
        id: envelope.id,
        sender: peer,
        recipient: this.identity.username,
        text: plaintext,
        timestamp: Date.now(),
        direction: 'incoming',
        envelopeType: envelope.envelope_type,
        msgNum: envelope.header.msg_num,
        pqCiphertextBytes: wasSealed || envelope.handshake?.pq_ciphertext ? 1088 : 0,
        sealed: wasSealed,
      });
    } catch (err) {
      if (err instanceof ReplayAttackError) {
        this.messages.push({
          id: randomId(10),
          sender: 'MetaShield-PQ Security Guard',
          recipient: this.identity.username,
          text: `Replay Attack Defeated (msg #${envelope.header.msg_num} from ${peer})`,
          timestamp: Date.now(),
          direction: 'security_alert',
          alertKind: 'replay',
          alertDetail:
            'Double Ratchet replay protection detected a duplicate (DH_pub, msg_num) pair. Message key was already erased for forward secrecy.',
        });
      } else if (err instanceof TamperDetectedError) {
        this.messages.push({
          id: randomId(10),
          sender: 'MetaShield-PQ Security Guard',
          recipient: this.identity.username,
          text: `In-Transit Tampering Defeated (from ${peer})`,
          timestamp: Date.now(),
          direction: 'security_alert',
          alertKind: 'tamper',
          alertDetail:
            'AES-256-GCM 128-bit authentication tag verification failed over ciphertext + AAD header. Ratchet state rolled back safely without corruption.',
        });
      } else {
        this.messages.push({
          id: randomId(10),
          sender: 'MetaShield-PQ Security Guard',
          recipient: this.identity.username,
          text: `Envelope Rejected (${peer})`,
          timestamp: Date.now(),
          direction: 'security_alert',
          alertKind: 'tamper',
          alertDetail: err instanceof Error ? err.message : String(err),
        });
      }
    }
    this.emit();
  }
}
