import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity,
  Columns2,
  Radio,
  RotateCcw,
  Sparkles,
  User,
  X,
} from 'lucide-react';
import {
  armAttack,
  clearWiretapEvents,
  fetchEvaluationReport,
  fetchLiveTelemetry,
  fetchPrivacyConfig,
  fetchUsers,
  resetRelayServer,
  setPrivacyConfig,
  triggerReplayAttack,
  wsUrl,
} from './api';
import { AttackBar } from './components/AttackBar';
import { AuditReportsView } from './components/AuditReportsView';
import { ChatPane } from './components/ChatPane';
import { MetadataGraphView } from './components/MetadataGraphView';
import { RatchetGraph } from './components/RatchetGraph';
import { SafetyNumberModal } from './components/SafetyNumberModal';
import { TrafficLabView } from './components/TrafficLabView';
import { WireInspector } from './components/WireInspector';
import { AegisClient, type ClientStateSnapshot } from './crypto/client';
import {
  DEFENSE_CONFIGS,
  POISSON_CHAFF_RATE_HZ,
  samplePoissonDelayMs,
  type DefenseConfigId,
} from './crypto/privacy';
import type {
  AttackMode,
  AttackState,
  EvaluationReportBundle,
  LiveTelemetry,
  UserSummary,
  WirePacketEvent,
} from './crypto/types';

type MainTab = 'studio' | 'traffic_lab' | 'metadata_graph' | 'reports';
type StudioMode = 'dual' | 'single';
type InspectorTab = 'wire' | 'ratchet';

export function App() {
  const [mainTab, setMainTab] = useState<MainTab>('studio');
  const [navCurtainOpen, setNavCurtainOpen] = useState(false);
  const [studioMode, setStudioMode] = useState<StudioMode>('dual');
  const [inspectorTab, setInspectorTab] = useState<InspectorTab>('wire');
  const [ratchetViewIdx, setRatchetViewIdx] = useState(0);

  // Defense Configuration (Configs A-E) & Evaluation Artifacts
  const [defenseConfig, setDefenseConfig] = useState<DefenseConfigId>('E');
  const [autoChaff, setAutoChaff] = useState(false);
  const [telemetry, setTelemetry] = useState<LiveTelemetry | null>(null);
  const [evalReport, setEvalReport] = useState<EvaluationReportBundle | null>(null);

  // Wiretap & Attack Simulator state (streamed from FastAPI /ws/wiretap)
  const [wireEvents, setWireEvents] = useState<WirePacketEvent[]>([]);
  const [wireConnected, setWireConnected] = useState(false);
  const [attackState, setAttackState] = useState<AttackState>({
    armed_mode: 'none',
    captured_envelopes: 0,
    total_attacks_executed: 0,
  });
  const [attackBusy, setAttackBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  // Split-Screen Studio clients (Alice & Bob)
  const aliceRef = useRef<AegisClient | null>(null);
  const bobRef = useRef<AegisClient | null>(null);
  const [aliceState, setAliceState] = useState<ClientStateSnapshot | null>(null);
  const [bobState, setBobState] = useState<ClientStateSnapshot | null>(null);

  // Single-User Mode client
  const singleRef = useRef<AegisClient | null>(null);
  const [singleState, setSingleState] = useState<ClientStateSnapshot | null>(null);
  const [singleUsernameInput, setSingleUsernameInput] = useState('');
  const [singlePeer, setSinglePeer] = useState('');
  const [directoryUsers, setDirectoryUsers] = useState<UserSummary[]>([]);

  // Safety Number modal
  const [safetyModal, setSafetyModal] = useState<{
    localUser: string;
    peerUser: string;
    safetyNumber: string;
  } | null>(null);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 4200);
  }, []);

  // Load evaluation artifacts & initial privacy config
  useEffect(() => {
    void fetchEvaluationReport().then(setEvalReport).catch(() => {});
    void fetchPrivacyConfig()
      .then((cfg) => setDefenseConfig(cfg.active_config_id))
      .catch(() => {});
    void fetchLiveTelemetry().then(setTelemetry).catch(() => {});
  }, []);

  // Subscribe to Live Wiretap WebSocket
  useEffect(() => {
    let closed = false;
    let ws: WebSocket | null = null;
    let retryTimer: number | undefined;

    const connectWire = () => {
      if (closed) return;
      ws = new WebSocket(wsUrl('/ws/wiretap'));
      ws.onopen = () => setWireConnected(true);
      ws.onclose = () => {
        setWireConnected(false);
        if (!closed) {
          retryTimer = window.setTimeout(connectWire, 2000);
        }
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === 'snapshot') {
            setWireEvents(msg.events || []);
            if (msg.attack_state) setAttackState(msg.attack_state);
            if (msg.privacy_config) setDefenseConfig(msg.privacy_config.active_config_id);
            if (msg.telemetry) setTelemetry(msg.telemetry);
          } else if (msg.type === 'wire_event') {
            setWireEvents((prev) => [...prev.slice(-249), msg.event]);
            if (msg.telemetry) setTelemetry(msg.telemetry);
          } else if (msg.type === 'attack_state') {
            setAttackState(msg.attack_state);
          } else if (msg.type === 'privacy_config' && msg.config) {
            setDefenseConfig(msg.config.active_config_id);
          } else if (msg.type === 'telemetry' && msg.telemetry) {
            setTelemetry(msg.telemetry);
          }
        } catch {
          // ignore
        }
      };
    };

    connectWire();
    return () => {
      closed = true;
      if (retryTimer) window.clearTimeout(retryTimer);
      ws?.close();
    };
  }, []);

  // Boot Split-Screen Studio (Alice & Bob)
  const bootStudio = useCallback(async () => {
    aliceRef.current?.disconnect();
    bobRef.current?.disconnect();

    const alice = new AegisClient('Alice');
    const bob = new AegisClient('Bob');
    aliceRef.current = alice;
    bobRef.current = bob;

    alice.subscribe(setAliceState);
    bob.subscribe(setBobState);

    try {
      await Promise.all([alice.connect(), bob.connect()]);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to connect to FastAPI relay');
    }
  }, [showToast]);

  useEffect(() => {
    if (studioMode === 'dual') {
      singleRef.current?.disconnect();
      singleRef.current = null;
      setSingleState(null);
      void bootStudio();
    } else {
      aliceRef.current?.disconnect();
      bobRef.current?.disconnect();
      aliceRef.current = null;
      bobRef.current = null;
      setAliceState(null);
      setBobState(null);
      void fetchUsers().then(setDirectoryUsers).catch(() => {});
    }
    return () => {
      aliceRef.current?.disconnect();
      bobRef.current?.disconnect();
    };
  }, [studioMode, bootStudio]);

  const handleSelectDefenseConfig = async (id: DefenseConfigId) => {
    setDefenseConfig(id);
    try {
      await setPrivacyConfig(id);
      showToast(`Activated ${DEFENSE_CONFIGS[id].name}`);
    } catch {
      // local state already updated
    }
  };

  const handleEmitChaff = async () => {
    const sender = studioMode === 'dual' ? aliceRef.current : singleRef.current;
    const recipient = studioMode === 'dual' ? 'Bob' : singlePeer;
    if (!sender || !recipient) return;
    try {
      await sender.sendChaffPacket(recipient, defenseConfig);
      showToast(`Emitted 4 KB PQ Sealed Chaff packet (indistinguishable from real traffic on the wire).`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to emit chaff');
    }
  };

  // Live continuous Exp(1.25 Hz) Poisson cover-traffic scheduler (matching backend/privacy/shaper.py)
  useEffect(() => {
    if (!autoChaff) return;
    let cancelled = false;
    let timerId: ReturnType<typeof setTimeout> | null = null;
    let turn = 0;

    const scheduleNext = () => {
      if (cancelled) return;
      const delayMs = samplePoissonDelayMs(POISSON_CHAFF_RATE_HZ);
      timerId = setTimeout(async () => {
        if (cancelled) return;
        const sender =
          studioMode === 'dual'
            ? turn % 2 === 0
              ? aliceRef.current
              : bobRef.current
            : singleRef.current;
        const recipient =
          studioMode === 'dual' ? (turn % 2 === 0 ? 'Bob' : 'Alice') : singlePeer;
        turn += 1;
        if (sender && recipient) {
          try {
            await sender.sendChaffPacket(recipient, defenseConfig);
          } catch {
            // ignore transient disconnect during mode switch
          }
        }
        scheduleNext();
      }, delayMs);
    };

    scheduleNext();
    return () => {
      cancelled = true;
      if (timerId !== null) clearTimeout(timerId);
    };
  }, [autoChaff, studioMode, singlePeer, defenseConfig]);

  const handleToggleAutoChaff = () => {
    setAutoChaff((prev) => {
      const next = !prev;
      showToast(
        next
          ? `Auto Poisson Chaff enabled (Exp(${POISSON_CHAFF_RATE_HZ} Hz) · ~800 ms mean interval · 4 KB PQ Sealed cells).`
          : 'Auto Poisson Chaff stopped.',
      );
      return next;
    });
  };

  const handleArmAttack = async (attackMode: AttackMode) => {
    setAttackBusy(true);
    try {
      const next = await armAttack(attackMode);
      setAttackState(next);
      if (attackMode !== 'none') {
        showToast(`Attack armed (${attackMode}) — send any message to watch client crypto defeat it.`);
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to arm attack');
    } finally {
      setAttackBusy(false);
    }
  };

  const handleReplay = async () => {
    setAttackBusy(true);
    try {
      await triggerReplayAttack();
      showToast('Replayed last captured ciphertext! Watch the receiver block it.');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Replay failed');
    } finally {
      setAttackBusy(false);
    }
  };

  const handleSimulateMitmNow = async () => {
    setAttackBusy(true);
    try {
      await armAttack('mitm_prekey_swap');
      const initiator = studioMode === 'dual' ? aliceRef.current : singleRef.current;
      const target = studioMode === 'dual' ? 'Bob' : singlePeer;
      if (initiator && target) {
        try {
          await initiator.establishSession(target, true);
        } catch {
          showToast('MITM Pre-Key Swap defeated! Ed25519 signature check caught the forged ML-KEM-768 key.');
        }
      } else {
        showToast('MITM Pre-Key Swap armed for next handshake!');
      }
    } finally {
      setAttackBusy(false);
    }
  };

  const handleResetDemo = async () => {
    await resetRelayServer();
    setWireEvents([]);
    if (studioMode === 'dual') {
      await bootStudio();
    } else if (singleRef.current) {
      const name = singleRef.current.identity.username;
      singleRef.current.disconnect();
      const fresh = new AegisClient(name);
      singleRef.current = fresh;
      fresh.subscribe(setSingleState);
      await fresh.connect();
    }
    showToast('Fresh Ed25519, X25519, and ML-KEM-768 keypairs generated.');
  };

  const handleSingleConnect = async () => {
    const clean = singleUsernameInput.trim();
    if (!clean) return;
    singleRef.current?.disconnect();
    const client = new AegisClient(clean);
    singleRef.current = client;
    client.subscribe(setSingleState);
    try {
      await client.connect();
      const users = await fetchUsers();
      setDirectoryUsers(users);
      const firstOther = users.find((u) => u.username !== clean);
      if (firstOther) setSinglePeer(firstOther.username);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Connection failed');
    }
  };

  const ratchetSnapshots =
    studioMode === 'dual'
      ? [
          { label: 'Alice Session', snapshot: aliceState?.sessions['Bob'] },
          { label: 'Bob Session', snapshot: bobState?.sessions['Alice'] },
        ]
      : [
          {
            label: singleState ? `${singleState.username} ↔ ${singlePeer || '?'}` : 'Local Session',
            snapshot: singlePeer ? singleState?.sessions[singlePeer] : undefined,
          },
        ];

  const tabIndexMap: Record<MainTab, number> = {
    studio: 0,
    traffic_lab: 1,
    metadata_graph: 2,
    reports: 3,
  };
  const activeChapterIdx = tabIndexMap[mainTab];

  const navChapters: Array<{ id: MainTab; num: string; title: string; desc: string }> = [
    {
      id: 'studio',
      num: '01',
      title: 'Live Studio',
      desc: 'Dual Alice ↔ Bob PQXDH clients, Active Attacker Simulator & Zero-Knowledge Wire Inspector',
    },
    {
      id: 'traffic_lab',
      num: '02',
      title: 'Traffic-Analysis Lab',
      desc: '5-Configuration Privacy vs. Cost Ablation (Configs A–E) & Confusion Matrices',
    },
    {
      id: 'metadata_graph',
      num: '03',
      title: 'Metadata & Ratchet Graph',
      desc: 'Relay-Observed Isometric Social Topology, Size Entropy & Double Ratchet Key Schedule',
    },
    {
      id: 'reports',
      num: '04',
      title: 'Audit Reports',
      desc: 'Per-Stage Cryptographic Latency, Bounded Queue Accounting & JSON/CSV Evidence Export',
    },
  ];

  return (
    <div className="app-shell">
      {/* Ultra-thin right-edge vertical progress rail (Vensa One motif) */}
      <div className="edge-scroll-rail" aria-hidden="true">
        <div
          className="edge-scroll-thumb"
          style={{
            height: '25%',
            transform: `translateY(${activeChapterIdx * 100}%)`,
          }}
        />
      </div>

      <header className="topbar">
        <div className="brand">
          {/* Vensa One Signature 3-Axis Isometric Architectural Logo Box */}
          <div className="brand-mark" aria-hidden="true">
            <svg width="34" height="34" viewBox="0 0 36 36" fill="none">
              <line x1="18" y1="5" x2="18" y2="22" stroke="#C8F200" strokeWidth="1.8" />
              <line x1="18" y1="22" x2="6" y2="30" stroke="#C8F200" strokeWidth="1.8" />
              <line x1="18" y1="22" x2="30" y2="30" stroke="#C8F200" strokeWidth="1.8" />
              <text
                x="15"
                y="19"
                fill="#C8F200"
                fontSize="4.6"
                fontFamily="JetBrains Mono, monospace"
                letterSpacing="0.08em"
                transform="rotate(-90 15 19)"
              >
                PQ·V2
              </text>
            </svg>
          </div>
          <div>
            <div className="brand-title">
              MetaShield-PQ
              <span className="pill pill-violet">ML-KEM-768 + Sealed</span>
              <span className="pill pill-lime">0{activeChapterIdx + 1} / 04</span>
            </div>
            <div className="brand-sub">
              Post-Quantum Metadata-Private Messaging &amp; Side-Channel Telemetry
            </div>
          </div>
        </div>

        {/* Chapter-Indexed Architectural Navigation */}
        <nav className="nav-links" aria-label="Primary Views">
          {navChapters.map((ch) => (
            <button
              key={ch.id}
              type="button"
              className={`nav-btn ${mainTab === ch.id ? 'active' : ''}`}
              onClick={() => setMainTab(ch.id)}
            >
              <span className="chapter-badge">{ch.num}</span>
              {ch.title}
            </button>
          ))}
        </nav>

        <div className="topbar-controls">
          <span className={`pill ${wireConnected ? 'pill-emerald' : 'pill-rose'}`}>
            <span className={`status-dot ${wireConnected ? '' : 'red'}`} />
            {wireConnected ? 'Relay Connected' : 'Relay Offline'}
          </span>

          <button
            type="button"
            className="icon-circle-btn"
            onClick={handleResetDemo}
            title="Regenerate fresh keys and reset relay"
            aria-label="Reset Keys"
          >
            <RotateCcw size={13} />
          </button>

          {/* Vensa One 3-Bar Ascending NAV Trigger */}
          <button
            type="button"
            className="vensa-nav-trigger"
            onClick={() => setNavCurtainOpen(true)}
            title="Open architectural chapter menu"
          >
            <span className="vensa-bars" aria-hidden="true">
              <span />
              <span />
              <span />
            </span>
            <span className="vensa-nav-label">NAV</span>
          </button>
        </div>
      </header>

      {/* Stepped Architectural Column Curtain Overlay (Vensa One Signature) */}
      {navCurtainOpen && (
        <div className="curtain-overlay" role="dialog" aria-label="Navigation Menu">
          {[0, 1, 2, 3, 4, 5, 6].map((col) => (
            <div
              key={col}
              className={`curtain-col ${col === 1 || col === 4 ? 'accent-step' : ''}`}
            />
          ))}
          <div className="curtain-content">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <span className="chapter-badge lime">PQ</span>
                <span className="mono" style={{ fontSize: 11, letterSpacing: '0.16em', color: '#9aa1b0' }}>
                  METASHIELD-PQ · ARCHITECTURAL INDEX
                </span>
              </div>
              <button
                type="button"
                className="btn"
                onClick={() => setNavCurtainOpen(false)}
                aria-label="Close navigation menu"
              >
                <X size={14} /> CLOSE
              </button>
            </div>

            <div className="curtain-grid">
              {navChapters.map((ch) => (
                <button
                  key={ch.id}
                  type="button"
                  className={`curtain-link ${mainTab === ch.id ? 'active' : ''}`}
                  onClick={() => {
                    setMainTab(ch.id);
                    setNavCurtainOpen(false);
                  }}
                >
                  <div className="curtain-link-title">
                    <span className={`chapter-badge ${mainTab === ch.id ? 'lime' : ''}`}>{ch.num}</span>
                    {ch.title}
                  </div>
                  <div className="curtain-link-desc">{ch.desc}</div>
                </button>
              ))}
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                borderTop: '1px solid rgba(255,255,255,0.09)',
                paddingTop: 14,
                fontSize: 11,
                color: '#676e7d',
              }}
              className="mono"
            >
              <span>ML-KEM-768 (FIPS 203) · X25519 · Double Ratchet · PQ Sealed Sender</span>
              <span>Active Defense: Config {defenseConfig}</span>
            </div>
          </div>
        </div>
      )}

      {/* Defense Config Strip (Live Configs A-E Selector) */}
      <div className="defense-bar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <span className="defense-label">Privacy Defense Config:</span>
          {(['A', 'B', 'C', 'D', 'E'] as DefenseConfigId[]).map((cid) => (
            <button
              key={cid}
              type="button"
              className={`btn ${defenseConfig === cid ? 'btn-pq active' : ''}`}
              style={{ padding: '4px 9px', fontSize: 11.5 }}
              onClick={() => void handleSelectDefenseConfig(cid)}
              title={DEFENSE_CONFIGS[cid].description}
            >
              {DEFENSE_CONFIGS[cid].shortLabel}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <button
            type="button"
            className={`btn btn-pq ${autoChaff ? 'active' : ''}`}
            style={{ padding: '4px 10px', fontSize: 11.5 }}
            onClick={handleToggleAutoChaff}
            title={`Toggle continuous Exp(${POISSON_CHAFF_RATE_HZ} Hz) Poisson decoy chaff cover traffic`}
          >
            <Radio size={12} /> {autoChaff ? 'Poisson Chaff: ON (1.25 Hz)' : 'Auto Chaff (1.25 Hz)'}
          </button>

          <button
            type="button"
            className="btn btn-pq"
            style={{ padding: '4px 10px', fontSize: 11.5 }}
            onClick={() => void handleEmitChaff()}
            title="Send a single cryptographically indistinguishable 4 KB PQ Sealed Chaff packet"
          >
            <Sparkles size={12} /> Emit Decoy Chaff
          </button>

          {mainTab === 'studio' && (
            <div className="mode-switch">
              <button
                type="button"
                className={`mode-btn ${studioMode === 'dual' ? 'active' : ''}`}
                style={{ padding: '3px 8px', fontSize: 11 }}
                onClick={() => setStudioMode('dual')}
              >
                <Columns2 size={11} /> Dual
              </button>
              <button
                type="button"
                className={`mode-btn ${studioMode === 'single' ? 'active' : ''}`}
                style={{ padding: '3px 8px', fontSize: 11 }}
                onClick={() => setStudioMode('single')}
              >
                <User size={11} /> Single
              </button>
            </div>
          )}
        </div>
      </div>

      {mainTab === 'studio' && (
        <AttackBar
          attackState={attackState}
          onArm={handleArmAttack}
          onReplay={handleReplay}
          onTestMitmNow={handleSimulateMitmNow}
          busy={attackBusy}
        />
      )}

      {toast && (
        <div
          style={{
            padding: '7px 18px',
            background: 'rgba(34, 211, 238, 0.12)',
            borderBottom: '1px solid rgba(34, 211, 238, 0.25)',
            fontSize: 12,
            color: '#a5f3fc',
          }}
        >
          {toast}
        </div>
      )}

      {/* VIEW 1: LIVE STUDIO */}
      {mainTab === 'studio' && (
        <main className="workspace-grid">
          {studioMode === 'dual' ? (
            <div className="chat-stage">
              <ChatPane
                username="Alice"
                peerUsername="Bob"
                fingerprint={aliceState?.fingerprint ?? 'Generating...'}
                connected={Boolean(aliceState?.connected)}
                chaffSent={aliceState?.chaffSent}
                chaffDropped={aliceState?.chaffDropped}
                messages={aliceState?.messages ?? []}
                session={aliceState?.sessions['Bob']}
                avatarVariant="alice"
                onSend={async (text, pqRekey) => {
                  await aliceRef.current?.sendMessage('Bob', text, {
                    triggerPqRekey: pqRekey,
                    defenseConfig,
                  });
                }}
                onOpenSafetyNumber={() => {
                  const s = aliceState?.sessions['Bob'];
                  if (s) {
                    setSafetyModal({ localUser: 'Alice', peerUser: 'Bob', safetyNumber: s.safetyNumber });
                  }
                }}
              />

              <ChatPane
                username="Bob"
                peerUsername="Alice"
                fingerprint={bobState?.fingerprint ?? 'Generating...'}
                connected={Boolean(bobState?.connected)}
                chaffSent={bobState?.chaffSent}
                chaffDropped={bobState?.chaffDropped}
                messages={bobState?.messages ?? []}
                session={bobState?.sessions['Alice']}
                avatarVariant="bob"
                onSend={async (text, pqRekey) => {
                  await bobRef.current?.sendMessage('Alice', text, {
                    triggerPqRekey: pqRekey,
                    defenseConfig,
                  });
                }}
                onOpenSafetyNumber={() => {
                  const s = bobState?.sessions['Alice'];
                  if (s) {
                    setSafetyModal({ localUser: 'Bob', peerUser: 'Alice', safetyNumber: s.safetyNumber });
                  }
                }}
              />
            </div>
          ) : (
            <div className="chat-stage single">
              {!singleState?.connected ? (
                <div className="single-setup">
                  <div style={{ fontWeight: 700, fontSize: 16 }}>Connect as Single E2EE Client</div>
                  <p style={{ fontSize: 12.5, color: '#94a3b8', lineHeight: 1.5 }}>
                    Open two browser tabs in Single-User mode to chat across separate browser memories
                    using live WebSockets.
                  </p>
                  <input
                    className="composer-input"
                    placeholder="Enter username (e.g., Charlie)"
                    value={singleUsernameInput}
                    onChange={(e) => setSingleUsernameInput(e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={!singleUsernameInput.trim()}
                    onClick={handleSingleConnect}
                  >
                    Generate Keys &amp; Register Bundle
                  </button>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10, minHeight: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span style={{ fontSize: 12, color: '#94a3b8' }}>Peer:</span>
                    <select
                      className="composer-input"
                      style={{ maxWidth: 220 }}
                      value={singlePeer}
                      onChange={(e) => setSinglePeer(e.target.value)}
                    >
                      <option value="">Select registered peer...</option>
                      {directoryUsers
                        .filter((u) => u.username !== singleState.username)
                        .map((u) => (
                          <option key={u.username} value={u.username}>
                            {u.username} ({u.online ? 'online' : 'offline'})
                          </option>
                        ))}
                    </select>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => void fetchUsers().then(setDirectoryUsers)}
                    >
                      Refresh Peers
                    </button>
                  </div>

                  <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
                    <ChatPane
                      username={singleState.username}
                      peerUsername={singlePeer || 'Select Peer'}
                      fingerprint={singleState.fingerprint}
                      connected={singleState.connected && Boolean(singlePeer)}
                      chaffSent={singleState.chaffSent}
                      chaffDropped={singleState.chaffDropped}
                      messages={singleState.messages}
                      session={singlePeer ? singleState.sessions[singlePeer] : undefined}
                      avatarVariant="alice"
                      onSend={async (text, pqRekey) => {
                        if (singlePeer) {
                          await singleRef.current?.sendMessage(singlePeer, text, {
                            triggerPqRekey: pqRekey,
                            defenseConfig,
                          });
                        }
                      }}
                      onOpenSafetyNumber={() => {
                        const s = singlePeer ? singleState.sessions[singlePeer] : undefined;
                        if (s) {
                          setSafetyModal({
                            localUser: singleState.username,
                            peerUser: singlePeer,
                            safetyNumber: s.safetyNumber,
                          });
                        }
                      }}
                    />
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Right: Live Wire Inspector & Ratchet State Visualizer */}
          <aside className="panel">
            <div className="panel-header">
              <div className="inspector-tabs">
                <button
                  type="button"
                  className={`tab-btn ${inspectorTab === 'wire' ? 'active' : ''}`}
                  onClick={() => setInspectorTab('wire')}
                >
                  <Radio size={13} />
                  Live Wire Inspector ({wireEvents.length})
                </button>
                <button
                  type="button"
                  className={`tab-btn ${inspectorTab === 'ratchet' ? 'active' : ''}`}
                  onClick={() => setInspectorTab('ratchet')}
                >
                  <Activity size={13} />
                  Ratchet Visualizer
                </button>
              </div>
            </div>

            {inspectorTab === 'wire' ? (
              <WireInspector
                events={wireEvents}
                onClear={() => {
                  void clearWiretapEvents();
                  setWireEvents([]);
                }}
              />
            ) : (
              <RatchetGraph
                snapshots={ratchetSnapshots}
                selectedIndex={Math.min(ratchetViewIdx, ratchetSnapshots.length - 1)}
                onSelect={setRatchetViewIdx}
              />
            )}
          </aside>
        </main>
      )}

      {/* VIEW 2: TRAFFIC-ANALYSIS LAB */}
      {mainTab === 'traffic_lab' && (
        <TrafficLabView
          report={evalReport}
          activeConfigId={defenseConfig}
          onSelectConfig={(id) => void handleSelectDefenseConfig(id)}
        />
      )}

      {/* VIEW 3: METADATA & RATCHET GRAPH */}
      {mainTab === 'metadata_graph' && (
        <MetadataGraphView
          telemetry={telemetry}
          ratchetSnapshots={ratchetSnapshots}
          selectedRatchetIdx={Math.min(ratchetViewIdx, ratchetSnapshots.length - 1)}
          onSelectRatchetIdx={setRatchetViewIdx}
        />
      )}

      {/* VIEW 4: AUDIT & ABLATION REPORTS */}
      {mainTab === 'reports' && (
        <AuditReportsView report={evalReport} telemetry={telemetry} wireEvents={wireEvents} />
      )}

      {safetyModal && (
        <SafetyNumberModal
          localUser={safetyModal.localUser}
          peerUser={safetyModal.peerUser}
          safetyNumber={safetyModal.safetyNumber}
          onClose={() => setSafetyModal(null)}
        />
      )}
    </div>
  );
}
export default App;
