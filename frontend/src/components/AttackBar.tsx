import { AlertTriangle, Cpu, KeyRound, Repeat, ShieldAlert, Zap } from 'lucide-react';
import type { AttackMode, AttackState } from '../crypto/types';

interface AttackBarProps {
  attackState: AttackState;
  onArm: (mode: AttackMode) => void;
  onReplay: () => void;
  onTestMitmNow: () => void;
  busy: boolean;
}

export function AttackBar({
  attackState,
  onArm,
  onReplay,
  onTestMitmNow,
  busy,
}: AttackBarProps) {
  const toggleMode = (mode: AttackMode) => {
    onArm(attackState.armed_mode === mode ? 'none' : mode);
  };

  return (
    <div className="attack-bar">
      <div className="attack-bar-left">
        <span className="attack-label">
          <ShieldAlert size={14} />
          Active Attacker Simulator
        </span>

        <button
          type="button"
          disabled={busy}
          className={`btn btn-danger ${attackState.armed_mode === 'tamper_ciphertext' ? 'armed' : ''}`}
          onClick={() => toggleMode('tamper_ciphertext')}
          title="Flip 1 bit in the next in-flight AES-256-GCM ciphertext at the relay"
        >
          <Zap size={13} />
          {attackState.armed_mode === 'tamper_ciphertext' ? 'ARMED: Flip 1 Bit Next Msg' : 'Tamper Ciphertext'}
        </button>

        <button
          type="button"
          disabled={busy}
          className={`btn btn-danger ${attackState.armed_mode === 'tamper_aad' ? 'armed' : ''}`}
          onClick={() => toggleMode('tamper_aad')}
          title="Modify ratchet header msg_num in transit to test AES-GCM AAD integrity"
        >
          <Cpu size={13} />
          {attackState.armed_mode === 'tamper_aad' ? 'ARMED: Tamper Header Next Msg' : 'Tamper AAD Header'}
        </button>

        <button
          type="button"
          disabled={busy || attackState.captured_envelopes === 0}
          className="btn btn-danger"
          onClick={onReplay}
          title="Re-inject the most recently captured encrypted packet to test replay protection"
        >
          <Repeat size={13} />
          Replay Last Packet ({attackState.captured_envelopes})
        </button>

        <button
          type="button"
          disabled={busy}
          className={`btn btn-danger ${attackState.armed_mode === 'mitm_prekey_swap' ? 'armed' : ''}`}
          onClick={onTestMitmNow}
          title="Simulate a compromised relay swapping Bob's ML-KEM-768 public key during handshake"
        >
          <KeyRound size={13} />
          Simulate MITM Key Swap
        </button>
      </div>

      <div className="attack-bar-right">
        {attackState.armed_mode !== 'none' ? (
          <span className="pill pill-rose">
            <AlertTriangle size={12} />
            Armed: {attackState.armed_mode} (send a message to trigger)
          </span>
        ) : (
          <span className="pill pill-emerald">
            Attacks Simulated: {attackState.total_attacks_executed}
          </span>
        )}
      </div>
    </div>
  );
}
