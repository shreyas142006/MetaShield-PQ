import { useState } from 'react';
import { ChevronDown, ChevronRight, EyeOff, Radio, ShieldAlert, Trash2 } from 'lucide-react';
import type { WirePacketEvent } from '../crypto/types';

interface WireInspectorProps {
  events: WirePacketEvent[];
  onClear: () => void;
}

export function WireInspector({ events, onClear }: WireInspectorProps) {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const totalBytes = events.reduce((acc, e) => acc + e.payload_bytes, 0);
  const sealedCount = events.filter((e) => e.sealed).length;
  const pqPackets = events.filter((e) => e.pq_ciphertext_bytes > 0).length;

  return (
    <>
      <div className="zk-banner">
        <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
          <EyeOff size={14} />
          <span>
            Relay View: <strong className="mono">plaintext = null</strong>
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span className="mono" style={{ fontSize: 11 }}>
            {events.length} pkts · {sealedCount} sealed · {pqPackets} ML-KEM · {(totalBytes / 1024).toFixed(1)} KB
          </span>
          <button type="button" className="btn" style={{ padding: '3px 7px' }} onClick={onClear}>
            <Trash2 size={12} />
          </button>
        </div>
      </div>

      <div className="wire-list">
        {events.length === 0 ? (
          <div className="empty-state">
            <Radio size={26} color="#10b981" />
            <div>Waiting for packets on the Zero-Knowledge Relay...</div>
          </div>
        ) : (
          [...events].reverse().map((ev) => {
            const isOpen = expandedId === ev.event_id;
            const isAttack = ev.event_type === 'attack_triggered';
            const isSealed = Boolean(ev.sealed);
            return (
              <div
                key={ev.event_id}
                className={`wire-card ${isAttack ? 'attack' : ''}`}
                onClick={() => setExpandedId(isOpen ? null : ev.event_id)}
              >
                <div className="wire-card-top">
                  <span
                    className="wire-direction"
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 5,
                      color: isSealed ? '#c4b5fd' : '#c8f200',
                    }}
                  >
                    {isOpen ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                    {ev.direction}
                  </span>
                  <span
                    className={`pill ${isAttack ? 'pill-rose' : isSealed ? 'pill-violet' : 'pill-cyan'}`}
                  >
                    {isAttack && <ShieldAlert size={11} />}
                    {ev.payload_bytes.toLocaleString()} B
                  </span>
                </div>

                <div className="wire-summary">{ev.summary}</div>

                <div className="wire-metrics">
                  <span className="pill pill-emerald" style={{ fontSize: 10 }}>
                    plaintext: null
                  </span>
                  {isSealed ? (
                    <span className="pill pill-violet" style={{ fontSize: 10 }}>
                      sender: NULL (PQ Sealed)
                    </span>
                  ) : ev.sender_visible_to_server ? (
                    <span className="pill pill-amber" style={{ fontSize: 10 }}>
                      sender exposed: {ev.sender_visible_to_server}
                    </span>
                  ) : null}
                  {ev.pq_ciphertext_bytes > 0 && (
                    <span className="pill pill-cyan" style={{ fontSize: 10 }}>
                      ML-KEM-768: {ev.pq_ciphertext_bytes} B
                    </span>
                  )}
                  <span className="mono" style={{ fontSize: 10, color: '#64748b', alignSelf: 'center' }}>
                    {new Date(ev.timestamp * 1000).toLocaleTimeString()}
                  </span>
                </div>

                {isOpen && (
                  <pre className="wire-code">{JSON.stringify(ev.raw_packet, null, 2)}</pre>
                )}
              </div>
            );
          })
        )}
      </div>
    </>
  );
}
