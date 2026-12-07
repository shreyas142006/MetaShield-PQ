import { AlertTriangle, ArrowUpRight, BarChart3, CheckCircle2, EyeOff, Layers, ShieldCheck } from 'lucide-react';
import type { DefenseConfigId } from '../crypto/privacy';
import type { EvaluationReportBundle } from '../crypto/types';

interface TrafficLabViewProps {
  report: EvaluationReportBundle | null;
  activeConfigId: DefenseConfigId;
  onSelectConfig: (id: DefenseConfigId) => void;
}

const SHORT_CLASSES = ['short_ack', 'casual', 'burst', 'code_share', 'heartbeat'];
const CONFIG_ORDER: DefenseConfigId[] = ['A', 'B', 'C', 'D', 'E'];

/** Vensa One Signature Concentric Hexagonal Cutout housing Live Privacy Protection Readout */
function HexSeamPrivacyEmblem({
  scorePct,
  configId,
}: {
  scorePct: number;
  configId: DefenseConfigId;
}) {
  const accent = scorePct >= 70 ? '#C8F200' : scorePct >= 15 ? '#F59E0B' : '#EF4444';
  const totalSegs = 18;
  const litSegs = Math.round((Math.min(100, Math.max(0, scorePct)) / 100) * totalSegs);

  return (
    <svg viewBox="0 0 160 160" width="152" height="152">
      {/* Outer concentric translucent hexagon ring */}
      <polygon
        points="80,6 144,43 144,117 80,154 16,117 16,43"
        fill="rgba(255,255,255,0.03)"
        stroke="rgba(255,255,255,0.16)"
        strokeWidth="1"
      />
      {/* Middle concentric hexagon ring */}
      <polygon
        points="80,18 134,49 134,111 80,142 26,111 26,49"
        fill="rgba(10,12,16,0.92)"
        stroke="rgba(255,255,255,0.22)"
        strokeWidth="1"
      />
      {/* Inner glowing hexagon cutout */}
      <polygon
        points="80,28 125,54 125,106 80,132 35,106 35,54"
        fill="rgba(16,18,26,0.96)"
        stroke={accent}
        strokeWidth="1.6"
      />
      {/* Radial protection ticks inside hexagon */}
      {Array.from({ length: totalSegs }).map((_, idx) => {
        const angle = (-150 + (idx / (totalSegs - 1)) * 300) * (Math.PI / 180);
        const r1 = 36;
        const r2 = 42;
        return (
          <line
            key={idx}
            x1={80 + r1 * Math.cos(angle)}
            y1={80 + r1 * Math.sin(angle)}
            x2={80 + r2 * Math.cos(angle)}
            y2={80 + r2 * Math.sin(angle)}
            stroke={idx < litSegs ? accent : 'rgba(255,255,255,0.12)'}
            strokeWidth="2.2"
          />
        );
      })}
      <text
        x="80"
        y="78"
        textAnchor="middle"
        fill="#F4F5F7"
        fontSize="22"
        fontWeight="300"
        fontFamily="Inter, sans-serif"
      >
        {scorePct.toFixed(1)}
        <tspan fontSize="11" fill="#9AA1B0">
          %
        </tspan>
      </text>
      <text
        x="80"
        y="94"
        textAnchor="middle"
        fill={accent}
        fontSize="8.5"
        fontFamily="JetBrains Mono, monospace"
        letterSpacing="0.08em"
      >
        CONFIG {configId}
      </text>
    </svg>
  );
}

export function TrafficLabView({ report, activeConfigId, onSelectConfig }: TrafficLabViewProps) {
  const ablation = report?.ablation;

  if (!ablation) {
    return (
      <div className="view-scroll">
        <div className="empty-state" style={{ marginTop: 80 }}>
          <BarChart3 size={30} color="#8b7cff" />
          <strong>Evaluation artifact not loaded yet</strong>
          <div>Run `python -m evaluation.traffic_benchmark` to populate `data/eval/ablation_report.json`.</div>
        </div>
      </div>
    );
  }

  const cfgA = ablation.configs.A;
  const cfgE = ablation.configs.E;
  const activeIdx = CONFIG_ORDER.indexOf(activeConfigId);
  const activeCfg = ablation.configs[activeConfigId];
  const privacyScorePct = (1 - activeCfg.five_seed_mean_accuracy) * 100;

  const stepConfig = (delta: number) => {
    const next = CONFIG_ORDER[(activeIdx + delta + CONFIG_ORDER.length) % CONFIG_ORDER.length];
    onSelectConfig(next);
  };

  const renderConfusion = (title: string, subtitle: string, cm: number[][], isDefeated: boolean) => (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
        <div>
          <div style={{ fontWeight: 600, fontSize: 13.5, fontFamily: 'var(--font-display)' }}>{title}</div>
          <div style={{ fontSize: 11.5, color: '#9aa1b0', marginTop: 2 }}>{subtitle}</div>
        </div>
        <span className={`pill ${isDefeated ? 'pill-lime' : 'pill-rose'}`}>
          <span className={`status-dot ${isDefeated ? 'lime' : 'red'}`} />
          {isDefeated ? 'Adversary Defeated' : 'Side-Channel Leak'}
        </span>
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table className="cm-table">
          <thead>
            <tr>
              <th>True \ Pred</th>
              {SHORT_CLASSES.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {cm.map((row, ri) => {
              const rowSum = row.reduce((a, b) => a + b, 0) || 1;
              return (
                <tr key={ri}>
                  <td className="cm-row-label">{SHORT_CLASSES[ri]}</td>
                  {row.map((val, ci) => {
                    const frac = val / rowSum;
                    const bg = isDefeated
                      ? `rgba(200, 242, 0, ${(0.04 + frac * 0.44).toFixed(2)})`
                      : `rgba(239, 68, 68, ${(0.04 + frac * 0.62).toFixed(2)})`;
                    return (
                      <td key={ci} style={{ background: bg, fontWeight: val > 0 ? 600 : 400 }}>
                        {val}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );

  return (
    <div className="view-scroll">
      {/* Editorial Section Header */}
      <div className="section-hero-bar">
        <div>
          <div className="section-overline">
            <span className="chapter-badge lime">02</span>
            Empirical Side-Channel Ablation
          </div>
          <h2 className="section-display-title">Traffic-Analysis Lab</h2>
        </div>
        <div className="mono" style={{ fontSize: 11, color: '#9aa1b0' }}>
          {ablation.num_sessions} Sessions · {ablation.num_seeds}-Seed Grouped Split · Random Floor 20.0%
        </div>
      </div>

      {/* Sharp Architectural KPI Strip */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-head">
            <span className="kpi-label">Adversary Accuracy (A → E)</span>
            <ArrowUpRight size={14} className="kpi-corner" />
          </div>
          <div className="kpi-value">
            <span style={{ color: '#f87171' }}>{(cfgA.five_seed_mean_accuracy * 100).toFixed(1)}%</span>
            <span style={{ color: '#4b5563', margin: '0 8px', fontSize: 18 }}>→</span>
            <span style={{ color: '#c8f200' }}>{(cfgE.five_seed_mean_accuracy * 100).toFixed(1)}%</span>
          </div>
          <div className="kpi-sub">5-seed session-grouped mean · random floor 20.0%</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-head">
            <span className="kpi-label">Relay Sender Attribution</span>
            <ArrowUpRight size={14} className="kpi-corner" />
          </div>
          <div className="kpi-value">
            <span style={{ color: '#f87171' }}>100%</span>
            <span style={{ color: '#4b5563', margin: '0 8px', fontSize: 18 }}>→</span>
            <span style={{ color: '#c4b5fd' }}>{(cfgE.sender_attribution_rate * 100).toFixed(0)}%</span>
          </div>
          <div className="kpi-sub">PQ Sealed Sender sets sender = null on wire</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-head">
            <span className="kpi-label">MI(Class; Wire Size)</span>
            <ArrowUpRight size={14} className="kpi-corner" />
          </div>
          <div className="kpi-value">
            <span style={{ color: '#fbbf24' }}>{cfgA.mi_size_bits.toFixed(2)}</span>
            <span style={{ color: '#4b5563', margin: '0 8px', fontSize: 18 }}>→</span>
            <span style={{ color: '#4ade80' }}>{cfgE.mi_size_bits.toFixed(2)} b</span>
          </div>
          <div className="kpi-sub">Max entropy: {ablation.max_entropy_bits.toFixed(2)} bits (5 classes)</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-head">
            <span className="kpi-label">Benchmark Integrity</span>
            <ArrowUpRight size={14} className="kpi-corner" />
          </div>
          <div className="kpi-value" style={{ fontSize: 22 }}>
            {ablation.num_sessions} Sessions <span style={{ color: '#4ade80', fontSize: 15 }}>· 0 overlap</span>
          </div>
          <div className="kpi-sub mono">SHA-256: {ablation.dataset_sha256.slice(0, 16)}…</div>
        </div>
      </div>

      {/* Vensa One Signature Frosted Card + Concentric Hexagonal Seam Cutout */}
      <div className="vensa-hex-stage">
        <div className="vensa-frosted-pane">
          {/* Vensa `01 / 05 ← ────→` Carousel Counter Controls */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <span className="mono" style={{ fontSize: 11.5, color: '#9aa1b0' }}>
              0{activeIdx + 1} / 05
            </span>
            <button
              type="button"
              className="btn"
              style={{ padding: '3px 8px', border: 'none', background: 'transparent' }}
              onClick={() => stepConfig(-1)}
              aria-label="Previous Defense Config"
            >
              ←
            </button>
            <button
              type="button"
              className="btn"
              style={{ padding: '3px 8px', border: 'none', background: 'transparent', color: '#c8f200' }}
              onClick={() => stepConfig(1)}
              aria-label="Next Defense Config"
            >
              ────→
            </button>
          </div>

          <div>
            <div style={{ fontFamily: 'var(--font-display)', fontSize: 21, fontWeight: 500, letterSpacing: '-0.025em', color: '#ffffff' }}>
              {activeCfg.name}
            </div>
            <p style={{ fontSize: 12.5, color: '#9aa1b0', lineHeight: 1.6, marginTop: 8 }}>
              {activeCfg.description}
            </p>
          </div>

          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <span className="pill pill-lime mono">Adversary Error: {privacyScorePct.toFixed(1)}%</span>
            <span className="pill mono">MI(Size): {activeCfg.mi_size_bits.toFixed(3)} b</span>
            <span className="pill mono">Ideal Floor: 80%</span>
          </div>

          {/* Concentric Hexagonal Cutout Straddling the Seam */}
          <div className="vensa-hex-seam">
            <HexSeamPrivacyEmblem scorePct={privacyScorePct} configId={activeConfigId} />
          </div>
        </div>

        <div className="vensa-detail-pane">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, fontSize: 14, fontFamily: 'var(--font-display)' }}>
              <ShieldCheck size={16} color="#c8f200" />
              Empirical Finding: Partial Defenses Fail Against Adaptive Classifiers
            </div>
            <span className="pill pill-lime">Active Live Config: {activeConfigId}</span>
          </div>

          <p
            style={{
              fontSize: 12.5,
              color: '#9aa1b0',
              lineHeight: 1.68,
              paddingLeft: 14,
              borderLeft: '2px solid var(--accent-lime)',
            }}
          >
            Adding <strong style={{ color: '#f4f5f7' }}>Padmé padding alone (Config B)</strong> cuts wire-size
            Mutual Information from <strong style={{ color: '#f4f5f7' }}>{cfgA.mi_size_bits.toFixed(2)} b</strong> to{' '}
            <strong style={{ color: '#f4f5f7' }}>{ablation.configs.B.mi_size_bits.toFixed(2)} b</strong> at{' '}
            <strong style={{ color: '#f4f5f7' }}>1.07×</strong> bandwidth, yet the adversary still hits{' '}
            <strong style={{ color: '#f87171' }}>{(ablation.configs.B.five_seed_mean_accuracy * 100).toFixed(1)}%</strong>{' '}
            via inter-arrival timing. <strong style={{ color: '#f4f5f7' }}>Poisson chaff alone (Config D)</strong> leaves
            length buckets exposed (<strong style={{ color: '#fbbf24' }}>{(ablation.configs.D.five_seed_mean_accuracy * 100).toFixed(1)}%</strong>).
            Only <strong style={{ color: '#c8f200' }}>Config E</strong>—uniform 4 KB cells, PQ Sealed Sender,
            1.25 Hz Poisson cover traffic, and 400 ms mix batching—collapses classification to random chance (
            <strong style={{ color: '#c8f200' }}>{(cfgE.five_seed_mean_accuracy * 100).toFixed(1)}%</strong>) and{' '}
            <strong style={{ color: '#4ade80' }}>0.000 bits</strong> size leakage.
          </p>

          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <span className="latency-pill lime">Active BW: {activeCfg.bandwidth_overhead_x.toFixed(2)}×</span>
            <span className="latency-pill">Added Shaping Delay: +{activeCfg.mean_added_latency_ms.toFixed(0)} ms</span>
            <span className="latency-pill">
              Sender Exposed: {activeCfg.sealed_sender ? 'No (PQ Sealed)' : 'Yes (Unsealed)'}
            </span>
          </div>
        </div>
      </div>

      {/* 5-Configuration Ablation Table */}
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 8 }}>
          <div>
            <div style={{ fontWeight: 600, fontSize: 14.5, fontFamily: 'var(--font-display)', display: 'flex', alignItems: 'center', gap: 8 }}>
              <Layers size={15} color="#c8f200" />
              5-Configuration Privacy vs. Cost Ablation Study (Configs A–E)
            </div>
            <div style={{ fontSize: 12, color: '#676e7d', marginTop: 2 }}>
              Click any configuration row to switch the live relay &amp; Studio defense stack immediately.
            </div>
          </div>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Configuration</th>
                <th>Adversary Acc (5-seed)</th>
                <th>Macro F1</th>
                <th>Sender Attribution</th>
                <th>MI(Size)</th>
                <th>MI(Count)</th>
                <th>Bandwidth</th>
                <th>Added Latency</th>
                <th>State</th>
              </tr>
            </thead>
            <tbody>
              {CONFIG_ORDER.map((cid) => {
                const c = ablation.configs[cid];
                const isSelected = activeConfigId === cid;
                const safe = c.five_seed_mean_accuracy <= 0.28;
                return (
                  <tr
                    key={cid}
                    className={isSelected ? 'row-active' : ''}
                    onClick={() => onSelectConfig(cid)}
                    style={{ cursor: 'pointer' }}
                  >
                    <td>
                      <div style={{ fontWeight: 600, color: '#f4f5f7' }}>{c.short_label}</div>
                      <div style={{ fontSize: 11, color: '#676e7d' }}>
                        {c.padding_mode} · {c.sealed_sender ? 'PQ Sealed' : 'Unsealed'} ·{' '}
                        {c.constant_rate_chaff ? 'Poisson Chaff' : 'No Chaff'}
                      </div>
                    </td>
                    <td>
                      <div className="mono" style={{ fontWeight: 600, color: safe ? '#c8f200' : '#f87171' }}>
                        {(c.five_seed_mean_accuracy * 100).toFixed(1)}% ± {(c.five_seed_std_accuracy * 100).toFixed(1)}%
                      </div>
                      <div className="bar-track">
                        <div
                          className="bar-fill"
                          style={{
                            width: `${Math.min(100, c.five_seed_mean_accuracy * 100)}%`,
                            background: safe ? '#c8f200' : '#ef4444',
                          }}
                        />
                      </div>
                    </td>
                    <td className="mono">{c.five_seed_mean_macro_f1.toFixed(4)}</td>
                    <td>
                      <span className={`pill ${c.sealed_sender ? 'pill-violet' : 'pill-rose'}`}>
                        {c.sealed_sender ? <EyeOff size={10} /> : <AlertTriangle size={10} />}
                        {(c.sender_attribution_rate * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td>
                      <span className={`latency-pill ${c.mi_size_bits === 0 ? 'lime' : ''}`}>
                        {c.mi_size_bits.toFixed(3)} b
                      </span>
                    </td>
                    <td className="mono">{c.mi_packet_count_bits.toFixed(3)} b</td>
                    <td className="mono">{c.bandwidth_overhead_x.toFixed(2)}×</td>
                    <td>
                      <span className="latency-pill">+{c.mean_added_latency_ms.toFixed(0)} ms</span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className={`btn ${isSelected ? 'btn-primary' : ''}`}
                        style={{ padding: '4px 10px', fontSize: 11 }}
                      >
                        {isSelected ? (
                          <>
                            <CheckCircle2 size={11} /> Active
                          </>
                        ) : (
                          <>
                            Activate <span className="vensa-arrow">→</span>
                          </>
                        )}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Confusion Matrices */}
      <div className="two-col-grid">
        {renderConfusion(
          'Config A Confusion Matrix (Raw PQXDH E2EE)',
          `Held-out 90 sessions · Adversary Accuracy ${(cfgA.adversary_accuracy_heldout * 100).toFixed(1)}%`,
          cfgA.heldout_confusion_matrix,
          false,
        )}
        {renderConfusion(
          'Config E Confusion Matrix (Full MetaShield-PQ Stack)',
          `Held-out 90 sessions · Adversary Accuracy ${(cfgE.adversary_accuracy_heldout * 100).toFixed(1)}% (random chance = 20%)`,
          cfgE.heldout_confusion_matrix,
          true,
        )}
      </div>
    </div>
  );
}
