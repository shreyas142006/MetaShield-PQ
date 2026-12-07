import type { DefenseConfigId, PaddingMode } from './privacy';

export type EnvelopeType = 'handshake_message' | 'ratchet_message' | 'pq_rekey_message';

export type AttackMode = 'none' | 'tamper_ciphertext' | 'tamper_aad' | 'mitm_prekey_swap';

export interface PreKeyBundle {
  username: string;
  identity_sign_pub: string;
  identity_dh_pub: string;
  identity_dh_sig: string;
  signed_prekey_dh_pub: string;
  signed_prekey_dh_sig: string;
  signed_prekey_pq_pub: string;
  signed_prekey_pq_sig: string;
  registered_at?: number;
  online?: boolean;
}

export interface UserSummary {
  username: string;
  identity_fingerprint: string;
  registered_at: number;
  online: boolean;
}

export interface RatchetHeader {
  dh_pub: string;
  prev_chain_len: number;
  msg_num: number;
  pq_rekey_pub?: string | null;
}

export interface HandshakeMetadata {
  sender_identity_sign_pub: string;
  sender_identity_dh_pub: string;
  sender_ephemeral_dh_pub: string;
  pq_ciphertext: string;
}

export interface EncryptedEnvelope {
  id: string;
  session_id: string;
  sender: string;
  recipient: string;
  timestamp: number;
  envelope_type: EnvelopeType;
  header: RatchetHeader;
  handshake?: HandshakeMetadata | null;
  nonce: string;
  ciphertext: string;
}

export interface WirePacketEvent {
  event_id: string;
  timestamp: number;
  direction: string;
  event_type:
    | 'prekey_upload'
    | 'prekey_fetch'
    | 'encrypted_envelope'
    | 'sealed_envelope'
    | 'attack_triggered';
  summary: string;
  plaintext_visible_to_server: null;
  sender_visible_to_server?: string | null;
  sealed?: boolean;
  payload_bytes: number;
  pq_ciphertext_bytes: number;
  attack_applied?: string | null;
  raw_packet: Record<string, unknown>;
}

export interface AttackState {
  armed_mode: AttackMode;
  target_user?: string | null;
  captured_envelopes: number;
  total_attacks_executed: number;
}

export interface RatchetStepEvent {
  id: string;
  timestamp: number;
  kind: 'pqxdh_init' | 'dh_ratchet' | 'pq_rekey' | 'symmetric_send' | 'symmetric_recv' | 'attack_blocked';
  label: string;
  rootKeyTag: string;
  chainKeyTag: string;
  msgKeyTag?: string;
}

export interface RatchetSnapshot {
  sessionId: string;
  localUser: string;
  peerUser: string;
  safetyNumber: string;
  rootKeyTag: string;
  sendingChainTag: string;
  receivingChainTag: string;
  lastMessageKeyTag: string;
  localDhPubTag: string;
  remoteDhPubTag: string;
  ns: number;
  nr: number;
  pn: number;
  dhRatchetCount: number;
  pqRekeyCount: number;
  seenMessageCount: number;
  history: RatchetStepEvent[];
}

export interface PrivacyConfigResponse {
  active_config_id: DefenseConfigId;
  name: string;
  short_label: string;
  padding_mode: PaddingMode;
  fixed_cell_bytes: number;
  sealed_sender: boolean;
  constant_rate_chaff: boolean;
  poisson_rate_hz: number;
  mix_window_ms: number;
  description: string;
}

export interface SocialGraphEdge {
  source: string;
  target: string;
  count: number;
  sealed: boolean;
}

export interface QueueMetrics {
  queue_depth: number;
  capacity: number;
  workers: number;
  policy: string;
  mix_window_ms: number;
  submitted: number;
  accepted: number;
  completed: number;
  duplicates: number;
  rejected_429: number;
  retries: number;
  dead_letter: number;
  unexplained_loss: number;
  peak_depth: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  dedup_cache_size: number;
  is_durable: boolean;
}

export interface LiveTelemetry {
  active_config_id: DefenseConfigId;
  total_packets_relayed: number;
  sealed_packets: number;
  unsealed_packets: number;
  sender_exposure_rate: number;
  unique_payload_sizes: number;
  size_entropy_bits: number;
  recent_sizes: number[];
  observed_social_graph: SocialGraphEdge[];
  queue_metrics: QueueMetrics;
}

export interface AblationConfigMetrics {
  config_id: DefenseConfigId;
  name: string;
  short_label: string;
  description: string;
  padding_mode: PaddingMode;
  sealed_sender: boolean;
  constant_rate_chaff: boolean;
  mix_window_ms: number;
  adversary_accuracy_heldout: number;
  adversary_macro_f1_heldout: number;
  five_seed_mean_accuracy: number;
  five_seed_std_accuracy: number;
  five_seed_mean_macro_f1: number;
  five_seed_std_macro_f1: number;
  sender_attribution_rate: number;
  mi_size_bits: number;
  mi_packet_count_bits: number;
  avg_wire_bytes_per_session: number;
  bandwidth_overhead_x: number;
  mean_added_latency_ms: number;
  heldout_confusion_matrix: number[][];
  heldout_per_class_recall: Record<string, number>;
}

export interface EvaluationReportBundle {
  available: boolean;
  ablation: {
    benchmark_version: string;
    dataset_sha256: string;
    activity_classes: string[];
    num_sessions: number;
    sessions_per_class: number;
    total_real_messages: number;
    train_test_split: string;
    num_seeds: number;
    random_guess_baseline: number;
    max_entropy_bits: number;
    configs: Record<DefenseConfigId, AblationConfigMetrics>;
  } | null;
  benchmarks: {
    iterations: number;
    stages: Record<string, { median_ms: number; mean_ms: number; p95_ms: number }>;
    sizes_bytes: Record<string, number>;
  } | null;
  queue_load: {
    queue_capacity: number;
    workers: number;
    policy: string;
    all_zero_unexplained_loss: boolean;
    runs: Array<{
      workload_label: string;
      target_events: number;
      streamed: number;
      accepted: number;
      completed: number;
      duplicates: number;
      rejected_429: number;
      dead_letter: number;
      unexplained_loss: number;
      peak_queue_depth: number;
      admission_eps: number;
      completed_eps: number;
      p50_latency_ms: number;
      p95_latency_ms: number;
      peak_memory_mb: number;
    }>;
  } | null;
}
