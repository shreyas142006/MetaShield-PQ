import { sha256 } from '@noble/hashes/sha2';
import {
  TamperDetectedError,
  aes256GcmDecrypt,
  aes256GcmEncrypt,
  concatBytes,
  fromBase64,
  generateX25519Keypair,
  hkdfSha256,
  mlKem768Decapsulate,
  mlKem768Encapsulate,
  randomId,
  toBase64,
  toHex,
  x25519Exchange,
} from './primitives';
import type { LocalIdentity } from './pqxdh';
import type { EncryptedEnvelope } from './types';

export type PaddingMode = 'none' | 'padme' | 'fixed_cell';
export type DefenseConfigId = 'A' | 'B' | 'C' | 'D' | 'E';

export interface DefenseConfigSpec {
  id: DefenseConfigId;
  shortLabel: string;
  name: string;
  paddingMode: PaddingMode;
  fixedCellBytes: number;
  sealedSender: boolean;
  constantRateChaff: boolean;
  mixWindowMs: number;
  description: string;
}

export const DEFENSE_CONFIGS: Record<DefenseConfigId, DefenseConfigSpec> = {
  A: {
    id: 'A',
    shortLabel: 'A: Raw E2EE',
    name: 'Config A: Raw Hybrid PQXDH + Double Ratchet',
    paddingMode: 'none',
    fixedCellBytes: 0,
    sealedSender: false,
    constantRateChaff: false,
    mixWindowMs: 0,
    description: 'Baseline post-quantum E2EE; leaks exact length, sender header, and typing cadence.',
  },
  B: {
    id: 'B',
    shortLabel: 'B: +Padmé',
    name: 'Config B: + Padmé Length Padding',
    paddingMode: 'padme',
    fixedCellBytes: 128,
    sealedSender: false,
    constantRateChaff: false,
    mixWindowMs: 0,
    description: 'Padmé padding hides exact message lengths with <=12% overhead.',
  },
  C: {
    id: 'C',
    shortLabel: 'C: +Sealed',
    name: 'Config C: + PQ Sealed Sender',
    paddingMode: 'padme',
    fixedCellBytes: 128,
    sealedSender: true,
    constantRateChaff: false,
    mixWindowMs: 0,
    description: 'Ephemeral ML-KEM-768 + X25519 outer shell hides sender identity from the relay.',
  },
  D: {
    id: 'D',
    shortLabel: 'D: +Chaff/Mix',
    name: 'Config D: + Poisson Chaff & Mix Window',
    paddingMode: 'padme',
    fixedCellBytes: 128,
    sealedSender: false,
    constantRateChaff: true,
    mixWindowMs: 400,
    description: 'Adds decoy cover traffic and 400 ms relay mix batching to mask timing bursts.',
  },
  E: {
    id: 'E',
    shortLabel: 'E: Full Stack',
    name: 'Config E: Full MetaShield-PQ Stack',
    paddingMode: 'fixed_cell',
    fixedCellBytes: 4096,
    sealedSender: true,
    constantRateChaff: true,
    mixWindowMs: 400,
    description: 'Uniform 4 KB cells + PQ Sealed Sender + Poisson Chaff + 400 ms Mix Window.',
  },
};

export interface SealedEnvelope {
  sealed_id: string;
  protocol: 'MetaShield-PQ-Sealed-v1';
  sender: null;
  recipient: string;
  timestamp: number;
  padding_mode: PaddingMode;
  sealed_ek_pub: string;
  sealed_pq_ciphertext: string;
  sealed_ciphertext: string;
}

const SEALED_INFO = new TextEncoder().encode('MetaShield-v1-PQ-SEALED-SENDER');

/** Padmé padded length (Nikitin et al., IEEE S&P 2019). */
export function padmeTargetLength(rawLen: number, minBytes = 128): number {
  const effective = Math.max(rawLen, minBytes);
  if (effective <= 1) return Math.max(1, minBytes);
  const e = Math.floor(Math.log2(effective));
  const s = e > 0 ? Math.floor(Math.log2(e)) + 1 : 1;
  const lastBits = Math.max(0, e - s);
  const bitMask = (1 << lastBits) - 1;
  return Math.max((effective + bitMask) & ~bitMask, minBytes);
}

export function padPayload(
  data: Uint8Array,
  mode: PaddingMode,
  minBytes = 128,
  fixedCellBytes = 512,
): Uint8Array {
  if (mode === 'none') return data;

  const header = new Uint8Array(4);
  new DataView(header.buffer).setUint32(0, data.length, false);
  const body = concatBytes(header, data);

  let target = body.length;
  if (mode === 'padme') {
    target = padmeTargetLength(body.length, minBytes);
  } else if (mode === 'fixed_cell') {
    const cells = Math.max(1, Math.ceil(body.length / fixedCellBytes));
    target = cells * fixedCellBytes;
  }

  const out = new Uint8Array(target);
  out.set(body, 0);
  return out;
}

export function unpadPayload(padded: Uint8Array, mode: PaddingMode): Uint8Array {
  if (mode === 'none') return padded;
  if (padded.length < 4) throw new Error('Padded payload too short');
  const realLen = new DataView(padded.buffer, padded.byteOffset, 4).getUint32(0, false);
  if (4 + realLen > padded.length) throw new Error('Invalid padding length prefix');
  return padded.subarray(4, 4 + realLen);
}

function buildSealedAad(
  recipient: string,
  ekPubB64: string,
  pqCtB64: string,
  paddingMode: PaddingMode,
): Uint8Array {
  const pqHash = toHex(sha256(fromBase64(pqCtB64)));
  return new TextEncoder().encode(
    `MetaShield-v1-SEAL|${recipient}|${ekPubB64}|${pqHash}|${paddingMode}`,
  );
}

/** Wrap an E2EE envelope (or decoy chaff) in a Post-Quantum Sealed Sender shell. */
export async function sealEnvelope(params: {
  innerEnvelope: EncryptedEnvelope | null;
  recipient: string;
  recipientSpkDhPub: Uint8Array;
  recipientSpkPqPub: Uint8Array;
  isChaff?: boolean;
  paddingMode?: PaddingMode;
  fixedCellBytes?: number;
}): Promise<SealedEnvelope> {
  const paddingMode = params.paddingMode ?? 'fixed_cell';
  const fixedCellBytes = params.fixedCellBytes ?? 4096;
  const isChaff = Boolean(params.isChaff);

  const innerRecord = {
    is_chaff: isChaff,
    envelope: isChaff ? null : params.innerEnvelope,
    pad_ts: Date.now() / 1000,
  };
  const rawInner = new TextEncoder().encode(JSON.stringify(innerRecord));
  const paddedInner = padPayload(rawInner, paddingMode, 1024, fixedCellBytes);

  const ek = generateX25519Keypair();
  const dhShared = x25519Exchange(ek.secretKey, params.recipientSpkDhPub);
  const { cipherText: pqCt, sharedSecret: pqShared } = mlKem768Encapsulate(params.recipientSpkPqPub);

  const material = hkdfSha256(
    new Uint8Array(32),
    concatBytes(dhShared, pqShared),
    SEALED_INFO,
    44,
  );
  const sealKey = material.slice(0, 32);
  const sealNonce = material.slice(32, 44);
  const ekPubB64 = toBase64(ek.publicKey);
  const pqCtB64 = toBase64(pqCt);

  const aad = buildSealedAad(params.recipient, ekPubB64, pqCtB64, paddingMode);
  const sealedCt = await aes256GcmEncrypt(sealKey, sealNonce, paddedInner, aad);

  return {
    sealed_id: randomId(12),
    protocol: 'MetaShield-PQ-Sealed-v1',
    sender: null,
    recipient: params.recipient,
    timestamp: Date.now() / 1000,
    padding_mode: paddingMode,
    sealed_ek_pub: ekPubB64,
    sealed_pq_ciphertext: pqCtB64,
    sealed_ciphertext: toBase64(sealedCt),
  };
}

/** Unseal a Post-Quantum Sealed Sender shell locally on the recipient. */
export async function unsealEnvelope(
  localId: LocalIdentity,
  sealed: SealedEnvelope,
): Promise<{ isChaff: boolean; envelope: EncryptedEnvelope | null }> {
  const ekPub = fromBase64(sealed.sealed_ek_pub);
  const pqCt = fromBase64(sealed.sealed_pq_ciphertext);
  const sealedCt = fromBase64(sealed.sealed_ciphertext);

  const dhShared = x25519Exchange(localId.spkDh.secretKey, ekPub);
  const pqShared = mlKem768Decapsulate(pqCt, localId.spkPq.secretKey);

  const material = hkdfSha256(
    new Uint8Array(32),
    concatBytes(dhShared, pqShared),
    SEALED_INFO,
    44,
  );
  const sealKey = material.slice(0, 32);
  const sealNonce = material.slice(32, 44);
  const aad = buildSealedAad(
    sealed.recipient,
    sealed.sealed_ek_pub,
    sealed.sealed_pq_ciphertext,
    sealed.padding_mode,
  );

  let paddedInner: Uint8Array;
  try {
    paddedInner = await aes256GcmDecrypt(sealKey, sealNonce, sealedCt, aad);
  } catch {
    throw new TamperDetectedError(
      'Sealed Sender AES-256-GCM tag failed — outer anonymous envelope was tampered in transit!',
    );
  }

  const rawInner = unpadPayload(paddedInner, sealed.padding_mode);
  const parsed = JSON.parse(new TextDecoder().decode(rawInner)) as {
    is_chaff?: boolean;
    envelope?: EncryptedEnvelope | null;
  };
  return {
    isChaff: Boolean(parsed.is_chaff),
    envelope: parsed.is_chaff ? null : (parsed.envelope ?? null),
  };
}

/** Default Loopix-inspired cover-traffic Poisson rate matching backend/privacy/shaper.py. */
export const POISSON_CHAFF_RATE_HZ = 1.25;

/**
 * Sample an inter-arrival delay (in milliseconds) from Exp(rateHz) for live
 * browser cover-traffic scheduling (mean = 1000 / rateHz = 800 ms at 1.25 Hz).
 */
export function samplePoissonDelayMs(
  rateHz: number = POISSON_CHAFF_RATE_HZ,
  rng: () => number = Math.random,
): number {
  const safeRate = Math.max(0.05, rateHz);
  const u = Math.min(1 - 1e-9, Math.max(1e-9, rng()));
  const delayMs = (-Math.log(1 - u) / safeRate) * 1000;
  return Math.max(120, Math.round(delayMs));
}
