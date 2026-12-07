import { Activity, Atom, Key, RefreshCw, ShieldAlert } from 'lucide-react';
import type { RatchetSnapshot } from '../crypto/types';

interface RatchetGraphProps {
  snapshots: Array<{ label: string; snapshot?: RatchetSnapshot }>;
  selectedIndex: number;
  onSelect: (idx: number) => void;
}

export function RatchetGraph({ snapshots, selectedIndex, onSelect }: RatchetGraphProps) {
  const active = snapshots[selectedIndex]?.snapshot;

  return (
    <div className="ratchet-body">
      {snapshots.length > 1 && (
        <div style={{ display: 'flex', gap: 6 }}>
          {snapshots.map((item, idx) => (
            <button
              key={item.label}
              type="button"
              className={`btn ${idx === selectedIndex ? 'btn-primary' : ''}`}
              onClick={() => onSelect(idx)}
            >
              {item.label}
            </button>
          ))}
        </div>
      )}

      {!active ? (
        <div className="empty-state">
          <Activity size={26} color="#a78bfa" />
          <div>
            <strong>No Active Ratchet Session Yet</strong>
          </div>
          <div>
            Send the first message to initialize the Hybrid PQXDH Root Key and Double Ratchet key
            chains.
          </div>
        </div>
      ) : (
        <>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            <span className="pill pill-cyan">
              <RefreshCw size={11} /> DH Ratchets: {active.dhRatchetCount}
            </span>
            <span className="pill pill-violet">
              <Atom size={11} /> ML-KEM-768 Encaps: {active.pqRekeyCount}
            </span>
            <span className="pill pill-emerald">
              Sent: {active.ns} · Recv: {active.nr}
            </span>
            <span className="pill pill-amber">Replay Guard: {active.seenMessageCount} seen</span>
          </div>

          <div className="key-node-grid">
            <div className="key-node">
              <div className="key-node-label">Root Key (HKDF-SHA256)</div>
              <div className="key-node-val violet">{active.rootKeyTag}</div>
            </div>
            <div className="key-node">
              <div className="key-node-label">Last Single-Use Msg Key</div>
              <div className="key-node-val amber">{active.lastMessageKeyTag}</div>
            </div>
            <div className="key-node">
              <div className="key-node-label">Sending Chain Key (CKs)</div>
              <div className="key-node-val">{active.sendingChainTag}</div>
            </div>
            <div className="key-node">
              <div className="key-node-label">Receiving Chain Key (CKr)</div>
              <div className="key-node-val emerald">{active.receivingChainTag}</div>
            </div>
            <div className="key-node">
              <div className="key-node-label">Local Ephemeral X25519</div>
              <div className="key-node-val">{active.localDhPubTag}</div>
            </div>
            <div className="key-node">
              <div className="key-node-label">Peer Ephemeral X25519</div>
              <div className="key-node-val emerald">{active.remoteDhPubTag}</div>
            </div>
          </div>

          <div style={{ fontSize: 11, color: '#94a3b8', lineHeight: 1.45 }}>
            Displayed values are truncated non-reversible SHA-256 visualization tags. Every message
            advances the symmetric KDF chain and erases prior message keys (forward secrecy).
          </div>

          <div>
            <div
              style={{
                fontSize: 11,
                fontWeight: 700,
                textTransform: 'uppercase',
                letterSpacing: '0.06em',
                color: '#94a3b8',
                marginBottom: 8,
                display: 'flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              <Key size={12} /> Key Evolution Timeline
            </div>
            <div className="timeline">
              {active.history.map((h) => (
                <div key={h.id} className={`timeline-item ${h.kind}`}>
                  <div>
                    <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 5 }}>
                      {h.kind === 'attack_blocked' && <ShieldAlert size={12} color="#f43f5e" />}
                      {h.label}
                    </div>
                    <div className="mono" style={{ fontSize: 10.5, color: '#64748b', marginTop: 3 }}>
                      RK:{h.rootKeyTag} → CK:{h.chainKeyTag}
                      {h.msgKeyTag ? ` → MK:${h.msgKeyTag}` : ''}
                    </div>
                  </div>
                  <span className="mono" style={{ fontSize: 10, color: '#64748b', flexShrink: 0 }}>
                    {new Date(h.timestamp).toLocaleTimeString()}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
