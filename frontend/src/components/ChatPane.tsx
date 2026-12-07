import { type FormEvent, useEffect, useRef, useState } from 'react';
import { Atom, EyeOff, Fingerprint, Lock, Send, ShieldAlert, ShieldCheck } from 'lucide-react';
import type { ChatMessageItem } from '../crypto/client';
import type { RatchetSnapshot } from '../crypto/types';

interface ChatPaneProps {
  username: string;
  peerUsername: string;
  fingerprint: string;
  connected: boolean;
  chaffSent?: number;
  chaffDropped?: number;
  messages: ChatMessageItem[];
  session?: RatchetSnapshot;
  avatarVariant: 'alice' | 'bob';
  onSend: (text: string, triggerPqRekey: boolean) => Promise<void>;
  onOpenSafetyNumber: () => void;
}

export function ChatPane({
  username,
  peerUsername,
  fingerprint,
  connected,
  chaffSent = 0,
  chaffDropped = 0,
  messages,
  session,
  avatarVariant,
  onSend,
  onOpenSafetyNumber,
}: ChatPaneProps) {
  const [draft, setDraft] = useState('');
  const [pqRekey, setPqRekey] = useState(false);
  const [sending, setSending] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages.length]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!draft.trim() || sending) return;
    setSending(true);
    try {
      await onSend(draft, pqRekey);
      setDraft('');
      setPqRekey(false);
    } finally {
      setSending(false);
    }
  };

  return (
    <section className="panel">
      <div className="panel-header">
        <div className="user-ident">
          <div className={`avatar avatar-${avatarVariant}`}>
            {username.slice(0, 1).toUpperCase()}
          </div>
          <div>
            <div className="user-name-row">
              <span>{username}</span>
              <span className={`status-dot ${connected ? '' : 'offline'}`} />
              <span className="pill pill-cyan">
                <Lock size={10} />
                {peerUsername ? `E2EE ↔ ${peerUsername}` : 'Idle'}
              </span>
            </div>
            <div className="fingerprint-sub">
              Ed25519 IK: {fingerprint}
              {(chaffSent > 0 || chaffDropped > 0) && (
                <span> · Chaff ↑{chaffSent}/↓{chaffDropped}</span>
              )}
            </div>
          </div>
        </div>

        <button
          type="button"
          className="btn"
          disabled={!session}
          onClick={onOpenSafetyNumber}
          title="Compare 60-digit Safety Numbers out-of-band to rule out MITM"
        >
          <Fingerprint size={13} />
          Safety #
        </button>
      </div>

      <div className="messages-scroll" ref={scrollRef}>
        {messages.length === 0 ? (
          <div className="empty-state">
            <ShieldCheck size={28} color="#c8f200" />
            <div>
              <strong>Zero-Trust E2EE Ready</strong>
            </div>
            <div>
              Send a message to <strong>{peerUsername}</strong> to trigger Hybrid{' '}
              <span className="mono">ML-KEM-768 + X25519</span> PQXDH, Double Ratchet, and active
              metadata-privacy shaping.
            </div>
          </div>
        ) : (
          messages.map((m) => {
            if (m.direction === 'security_alert') {
              return (
                <div key={m.id} className="msg-row security_alert">
                  <div className="alert-card">
                    <div className="alert-card-title">
                      <ShieldAlert size={15} />
                      {m.text}
                    </div>
                    <div className="alert-card-body">{m.alertDetail}</div>
                  </div>
                </div>
              );
            }

            const badgeLabel =
              m.envelopeType === 'handshake_message'
                ? 'PQXDH (ML-KEM-768 + X25519)'
                : m.envelopeType === 'pq_rekey_message'
                  ? 'PQ Re-Key (+1,088B ML-KEM)'
                  : `Double Ratchet #${m.msgNum ?? 0}`;

            const badgeClass =
              m.envelopeType === 'handshake_message'
                ? 'pill-cyan'
                : m.envelopeType === 'pq_rekey_message'
                  ? 'pill-violet'
                  : 'pill-emerald';

            return (
              <div key={m.id} className={`msg-row ${m.direction}`}>
                <div className="msg-bubble">{m.text}</div>
                <div className="msg-meta">
                  <span className={`pill ${badgeClass}`} style={{ fontSize: 10, padding: '1px 7px' }}>
                    {badgeLabel}
                  </span>
                  {m.sealed && (
                    <span className="pill pill-violet" style={{ fontSize: 10, padding: '1px 7px' }}>
                      <EyeOff size={9} /> PQ Sealed
                    </span>
                  )}
                  <span>AES-256-GCM</span>
                </div>
              </div>
            );
          })
        )}
      </div>

      <form className="composer" onSubmit={handleSubmit}>
        <button
          type="button"
          className={`btn btn-pq ${pqRekey ? 'active' : ''}`}
          disabled={!session}
          onClick={() => setPqRekey((v) => !v)}
          title="Attach a fresh ML-KEM-768 post-quantum key encapsulation to this message"
        >
          <Atom size={14} />
          PQ Re-Key
        </button>

        <input
          className="composer-input"
          placeholder={`Message ${peerUsername} (encrypted locally)...`}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          disabled={!connected || sending}
        />

        <button
          type="submit"
          className="btn btn-primary"
          disabled={!connected || sending || !draft.trim()}
        >
          <Send size={13} />
          Send
        </button>
      </form>
    </section>
  );
}
