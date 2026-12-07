import { CheckCircle2, Fingerprint, X } from 'lucide-react';

interface SafetyNumberModalProps {
  localUser: string;
  peerUser: string;
  safetyNumber: string;
  onClose: () => void;
}

export function SafetyNumberModal({
  localUser,
  peerUser,
  safetyNumber,
  onClose,
}: SafetyNumberModalProps) {
  const groups = safetyNumber.split(' ');

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 15 }}>
            <Fingerprint size={18} color="#c8f200" />
            Verify Safety Number
          </div>
          <button type="button" className="btn" style={{ padding: 5 }} onClick={onClose}>
            <X size={14} />
          </button>
        </div>

        <p style={{ fontSize: 12.5, color: '#94a3b8', marginTop: 10, lineHeight: 1.5 }}>
          Compare these 60 digits between <strong>{localUser}</strong> and{' '}
          <strong>{peerUser}</strong> over an out-of-band channel. Matching digits cryptographically
          confirm both Ed25519 identity keys and guarantee no MITM attack occurred.
        </p>

        <div className="safety-grid">
          {groups.map((g, idx) => (
            <div key={idx}>{g}</div>
          ))}
        </div>

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            fontSize: 12,
            color: '#10b981',
            background: 'rgba(16, 185, 129, 0.1)',
            border: '1px solid rgba(16, 185, 129, 0.28)',
            borderRadius: 8,
            padding: '8px 10px',
          }}
        >
          <CheckCircle2 size={15} />
          Derived deterministically via SHA-256 over sorted Ed25519 public identity keys.
        </div>
      </div>
    </div>
  );
}
