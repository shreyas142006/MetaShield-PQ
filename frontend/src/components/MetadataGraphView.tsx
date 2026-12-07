import { ArrowUpRight, EyeOff, Network, ShieldAlert } from 'lucide-react';
import type { LiveTelemetry, RatchetSnapshot } from '../crypto/types';
import { RatchetGraph } from './RatchetGraph';

interface MetadataGraphViewProps {
  telemetry: LiveTelemetry | null;
  ratchetSnapshots: Array<{ label: string; snapshot?: RatchetSnapshot }>;
  selectedRatchetIdx: number;
  onSelectRatchetIdx: (idx: number) => void;
}

/** Draws a Relay-inspired matte dark-slate isometric tower on the spatial canvas */
function IsometricTower({
  x,
  y,
  height,
  label,
  sublabel,
  accent,
}: {
  x: number;
  y: number;
  height: number;
  label: string;
  sublabel: string;
  accent: string;
}) {
  const w = 22;
  const d = 12;
  const topY = y - height;
  return (
    <g>
      {/* Subtle ground glow */}
      <ellipse cx={x} cy={y + 4} rx={30} ry={12} fill={accent} opacity="0.14" />
      {/* Left face */}
      <polygon
        points={`${x - w},${topY} ${x},${topY + d} ${x},${y + d} ${x - w},${y}`}
        fill="#151822"
        stroke="rgba(255,255,255,0.12)"
        strokeWidth="0.9"
      />
      {/* Right face */}
      <polygon
        points={`${x + w},${topY} ${x},${topY + d} ${x},${y + d} ${x + w},${y}`}
        fill="#0e1018"
        stroke="rgba(255,255,255,0.09)"
        strokeWidth="0.9"
      />
      {/* Glowing top roof */}
      <polygon
        points={`${x},${topY - d} ${x + w},${topY} ${x},${topY + d} ${x - w},${topY}`}
        fill="#1e2230"
        stroke={accent}
        strokeWidth="1.4"
      />
      {/* Inner roof glow core */}
      <polygon
        points={`${x},${topY - d * 0.52} ${x + w * 0.52},${topY} ${x},${topY + d * 0.52} ${x - w * 0.52},${topY}`}
        fill={accent}
        opacity="0.72"
      />
      {/* Floating HUD Callout Pin (Sharp 0px Architectural Tag) */}
      <line x1={x} y1={topY - d} x2={x} y2={topY - d - 16} stroke={accent} strokeWidth="1" opacity="0.7" />
      <rect
        x={x - 58}
        y={topY - d - 44}
        width="116"
        height="28"
        rx="0"
        fill="rgba(12, 14, 20, 0.92)"
        stroke="rgba(255,255,255,0.18)"
        strokeWidth="1"
      />
      <rect x={x - 58} y={topY - d - 44} width="2.5" height="28" fill={accent} />
      <circle cx={x - 46} cy={topY - d - 34} r="3" fill={accent} />
      <text
        x={x - 38}
        y={topY - d - 31}
        fill="#F4F5F7"
        fontSize="9.5"
        fontWeight="600"
        fontFamily="Inter, sans-serif"
      >
        {label}
      </text>
      <text
        x={x - 49}
        y={topY - d - 21}
        fill="#9AA1B0"
        fontSize="8"
        fontFamily="JetBrains Mono, monospace"
      >
        {sublabel}
      </text>
    </g>
  );
}

export function MetadataGraphView({
  telemetry,
  ratchetSnapshots,
  selectedRatchetIdx,
  onSelectRatchetIdx,
}: MetadataGraphViewProps) {
  const edges = telemetry?.observed_social_graph ?? [];
  const sizes = telemetry?.recent_sizes ?? [];
  const maxSize = Math.max(...sizes, 1);

  const uniquePeers = Array.from(new Set(edges.flatMap((e) => [e.source, e.target])));
  const positions = new Map<string, { x: number; y: number }>();
  positions.set('Relay', { x: 270, y: 175 });

  const presetSlots = [
    { x: 112, y: 142 },
    { x: 428, y: 142 },
    { x: 132, y: 224 },
    { x: 410, y: 224 },
  ];
  uniquePeers.forEach((name, idx) => {
    positions.set(name, presetSlots[idx % presetSlots.length]);
  });

  return (
    <div className="view-scroll">
      <div className="section-hero-bar">
        <div>
          <div className="section-overline">
            <span className="chapter-badge lime">03</span>
            Relay-Observed Topology &amp; Key Evolution
          </div>
          <h2 className="section-display-title">Metadata &amp; Ratchet Graph</h2>
        </div>
        <div className="mono" style={{ fontSize: 11, color: '#9aa1b0' }}>
          Zero-Knowledge Isometric Relay Topology · Forward Secrecy + PCS
        </div>
      </div>

      <div className="two-col-grid" style={{ flex: 1, minHeight: 0 }}>
      {/* Left: Isometric Relay Topology Canvas & Size Entropy */}
      <section className="panel" style={{ minHeight: 500 }}>
        <div className="panel-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, fontSize: 13.5 }}>
            <Network size={15} color="#8b7cff" />
            Relay-Observed Isometric Topology &amp; Size Entropy
          </div>
          <span
            className={`pill ${(telemetry?.sender_exposure_rate ?? 0) > 0 ? 'pill-rose' : 'pill-lime'}`}
          >
            <span className={`status-dot ${(telemetry?.sender_exposure_rate ?? 0) > 0 ? 'red' : 'lime'}`} />
            {telemetry?.total_packets_relayed
              ? `Sender Exposure: ${(telemetry.sender_exposure_rate * 100).toFixed(0)}%`
              : 'Idle · Zero Envelopes'}
          </span>
        </div>

        <div className="ratchet-body">
          <div className="key-node-grid">
            <div className="key-node">
              <div className="kpi-head" style={{ marginBottom: 4 }}>
                <span className="key-node-label" style={{ margin: 0 }}>Sealed Packets (sender=null)</span>
                <ArrowUpRight size={12} className="kpi-corner" />
              </div>
              <div className="key-node-val violet" style={{ fontSize: 22, fontWeight: 300 }}>
                {telemetry?.sealed_packets ?? 0}
              </div>
            </div>
            <div className="key-node">
              <div className="kpi-head" style={{ marginBottom: 4 }}>
                <span className="key-node-label" style={{ margin: 0 }}>Unsealed Packets (Exposed)</span>
                <ArrowUpRight size={12} className="kpi-corner" />
              </div>
              <div className="key-node-val" style={{ fontSize: 22, fontWeight: 300, color: '#f87171' }}>
                {telemetry?.unsealed_packets ?? 0}
              </div>
            </div>
            <div className="key-node">
              <div className="kpi-head" style={{ marginBottom: 4 }}>
                <span className="key-node-label" style={{ margin: 0 }}>Unique Wire Sizes</span>
                <ArrowUpRight size={12} className="kpi-corner" />
              </div>
              <div className="key-node-val" style={{ fontSize: 22, fontWeight: 300 }}>
                {telemetry?.unique_payload_sizes ?? 0}
              </div>
            </div>
            <div className="key-node">
              <div className="kpi-head" style={{ marginBottom: 4 }}>
                <span className="key-node-label" style={{ margin: 0 }}>Size Shannon Entropy</span>
                <ArrowUpRight size={12} className="kpi-corner" />
              </div>
              <div className="key-node-val amber" style={{ fontSize: 22, fontWeight: 300 }}>
                {(telemetry?.size_entropy_bits ?? 0).toFixed(3)} b
              </div>
            </div>
          </div>

          {/* Spatial Isometric Network Canvas */}
          <div className="iso-canvas">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
              <span className="pill" style={{ fontSize: 10.5 }}>
                <span className="status-dot" /> Relay Topology · Live
              </span>
              <span className="pill pill-violet" style={{ fontSize: 10.5 }}>
                Config {telemetry?.active_config_id ?? 'E'}
              </span>
            </div>

            {edges.length === 0 ? (
              <div style={{ height: 245, display: 'grid', placeItems: 'center', color: '#676e7d', fontSize: 12 }}>
                Send messages in Live Studio (try Config A, then switch to Config E) to compare isometric social-graph exposure.
              </div>
            ) : (
              <svg viewBox="0 0 540 270" style={{ width: '100%', height: 250 }}>
                <defs>
                  <marker id="arrow-exposed" markerWidth="7" markerHeight="7" refX="10" refY="3.5" orient="auto">
                    <path d="M0,0 L0,7 L7,3.5 z" fill="#EF4444" />
                  </marker>
                  <marker id="arrow-sealed" markerWidth="7" markerHeight="7" refX="10" refY="3.5" orient="auto">
                    <path d="M0,0 L0,7 L7,3.5 z" fill="#8B7CFF" />
                  </marker>
                </defs>

                {/* Subtle Isometric Floor Grid Lines */}
                {[-3, -2, -1, 0, 1, 2, 3].map((k) => (
                  <g key={k} opacity="0.18">
                    <line
                      x1={270 + k * 48 - 180}
                      y1={170 + k * 24 + 90}
                      x2={270 + k * 48 + 180}
                      y2={170 + k * 24 - 90}
                      stroke="#8B7CFF"
                      strokeWidth="0.8"
                    />
                    <line
                      x1={270 + k * 48 - 180}
                      y1={170 - k * 24 - 90}
                      x2={270 + k * 48 + 180}
                      y2={170 - k * 24 + 90}
                      stroke="#8B7CFF"
                      strokeWidth="0.8"
                    />
                  </g>
                ))}

                {/* Glowing Flow Pathways */}
                {edges.map((e, i) => {
                  const p1 = positions.get(e.source) ?? { x: 112, y: 142 };
                  const p2 = positions.get(e.target) ?? { x: 428, y: 142 };
                  const stroke = e.sealed ? '#8B7CFF' : '#EF4444';
                  // Place badge at 32% along edge (away from central Relay tower) and stagger vertically
                  const bx = p1.x + (p2.x - p1.x) * 0.34;
                  const by = p1.y + (p2.y - p1.y) * 0.34 + (e.sealed ? 16 : -26);
                  return (
                    <g key={`${e.source}-${e.target}-${i}`}>
                      <line
                        x1={p1.x}
                        y1={p1.y}
                        x2={p2.x}
                        y2={p2.y}
                        stroke={stroke}
                        strokeWidth={Math.min(3.5, 1.5 + e.count * 0.4)}
                        strokeDasharray={e.sealed ? '5 4' : undefined}
                        markerEnd={e.sealed ? 'url(#arrow-sealed)' : 'url(#arrow-exposed)'}
                      />
                      <rect
                        x={bx - 42}
                        y={by - 10}
                        width="84"
                        height="16"
                        rx="0"
                        fill="rgba(10,12,16,0.92)"
                        stroke={stroke}
                        strokeWidth="0.8"
                      />
                      <text
                        x={bx}
                        y={by + 1}
                        fill={e.sealed ? '#C4B5FD' : '#FCA5A5'}
                        fontSize="8.5"
                        fontFamily="JetBrains Mono, monospace"
                        textAnchor="middle"
                      >
                        {e.count} pkt · {e.sealed ? 'SEALED' : 'EXPOSED'}
                      </text>
                    </g>
                  );
                })}

                {/* Isometric Towers */}
                {Array.from(positions.entries()).map(([name, pos]) => {
                  const isSealed = name === 'SEALED_ANONYMOUS';
                  const isRelay = name === 'Relay';
                  const accent = isSealed ? '#8B7CFF' : isRelay ? '#C8F200' : '#22C55E';
                  const height = isRelay ? 54 : isSealed ? 44 : 38;
                  const sub = isSealed
                    ? 'sender = null'
                    : isRelay
                      ? 'plaintext = null'
                      : 'E2EE endpoint';
                  return (
                    <IsometricTower
                      key={name}
                      x={pos.x}
                      y={pos.y}
                      height={height}
                      label={isSealed ? 'SEALED (null)' : name}
                      sublabel={sub}
                      accent={accent}
                    />
                  );
                })}
              </svg>
            )}

            <div className="iso-legend">
              <div>Tower height = node role</div>
              <div>
                <span style={{ color: '#a78bfa' }}>Dashed</span> = PQ Sealed ·{' '}
                <span style={{ color: '#f87171' }}>Solid</span> = Exposed
              </div>
            </div>
          </div>

          {/* Micro-Bar Packet Size Histogram */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11.5, color: '#9aa1b0', marginBottom: 7 }}>
              <span>Wire Packet Size Distribution (Uniform = Zero Length Leakage)</span>
              <span className="mono" style={{ color: '#c8f200' }}>{sizes.length} pkts</span>
            </div>
            <div className="size-sparkline">
              {sizes.length === 0 ? (
                <div style={{ color: '#676e7d', fontSize: 11.5, margin: 'auto' }}>No packets observed yet</div>
              ) : (
                sizes.map((sz, i) => (
                  <div
                    key={i}
                    className="spark-bar"
                    style={{ height: `${Math.max(12, (sz / maxSize) * 100)}%` }}
                    title={`Packet #${i + 1}: ${sz.toLocaleString()} bytes`}
                  />
                ))
              )}
            </div>
          </div>

          {edges.some((e) => !e.sealed) ? (
            <div className="alert-card" style={{ background: 'rgba(245, 158, 11, 0.08)', borderColor: 'rgba(245, 158, 11, 0.3)' }}>
              <div className="alert-card-title" style={{ color: '#fbbf24' }}>
                <ShieldAlert size={14} /> Unsealed Social-Graph Edges Detected
              </div>
              <div className="alert-card-body" style={{ color: '#fde68a' }}>
                Under Configs A, B, or D, the relay observes explicit sender → recipient pairs. Switch to{' '}
                <strong>Config C or E</strong> to hide sender identity (`sender = null`).
              </div>
            </div>
          ) : edges.length > 0 ? (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                fontSize: 12,
                color: '#c4b5fd',
                background: 'rgba(139, 124, 255, 0.1)',
                border: '1px solid rgba(139, 124, 255, 0.28)',
                borderRadius: 12,
                padding: '10px 12px',
              }}
            >
              <EyeOff size={15} />
              All observed envelopes used PQ Sealed Sender — relay cannot attribute senders!
            </div>
          ) : null}
        </div>
      </section>

      {/* Right: Double Ratchet State Visualizer */}
      <section className="panel" style={{ minHeight: 500 }}>
        <div className="panel-header">
          <div style={{ fontWeight: 600, fontSize: 13.5 }}>Double Ratchet &amp; PQ Key-Schedule State</div>
          <span className="pill pill-lime">Forward Secrecy + PCS</span>
        </div>
        <RatchetGraph
          snapshots={ratchetSnapshots}
          selectedIndex={selectedRatchetIdx}
          onSelect={onSelectRatchetIdx}
        />
      </section>
      </div>
    </div>
  );
}
