import { ed25519, x25519 } from '@noble/curves/ed25519';
import { hkdf } from '@noble/hashes/hkdf';
import { hmac } from '@noble/hashes/hmac';
import { sha256 } from '@noble/hashes/sha2';
import { ml_kem768 } from '@noble/post-quantum/ml-kem';

export const DOMAIN_IK_DH = new TextEncoder().encode('AegisPQ-v1-IK-DH:');
export const DOMAIN_SPK_DH = new TextEncoder().encode('AegisPQ-v1-SPK-DH:');
export const DOMAIN_SPK_PQ = new TextEncoder().encode('AegisPQ-v1-SPK-PQ:');

export const INFO_PQXDH_RK = new TextEncoder().encode('AegisPQ-v1-PQXDH-RK');
export const INFO_DR_RK = new TextEncoder().encode('AegisPQ-v1-DR-RK');
export const INFO_DR_PQ_REKEY = new TextEncoder().encode('AegisPQ-v1-DR-PQ-REKEY');
export const INFO_DR_PQ_CHAIN = new TextEncoder().encode('AegisPQ-v1-DR-PQ-CHAIN');
export const INFO_DR_MSG = new TextEncoder().encode('AegisPQ-v1-DR-MSG');
export const PREFIX_SAFETY = new TextEncoder().encode('AegisPQ-v1-SAFETY:');

export class AegisCryptoError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'AegisCryptoError';
  }
}

export class SignatureVerificationError extends AegisCryptoError {
  constructor(message: string) {
    super(message);
    this.name = 'SignatureVerificationError';
  }
}

export class TamperDetectedError extends AegisCryptoError {
  constructor(message: string) {
    super(message);
    this.name = 'TamperDetectedError';
  }
}

export class ReplayAttackError extends AegisCryptoError {
  constructor(message: string) {
    super(message);
    this.name = 'ReplayAttackError';
  }
}

export function concatBytes(...arrays: Uint8Array[]): Uint8Array {
  const total = arrays.reduce((sum, a) => sum + a.length, 0);
  const out = new Uint8Array(total);
  let offset = 0;
  for (const a of arrays) {
    out.set(a, offset);
    offset += a.length;
  }
  return out;
}

export function bytesEqual(a: Uint8Array | null, b: Uint8Array | null): boolean {
  if (!a || !b || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) {
    diff |= a[i] ^ b[i];
  }
  return diff === 0;
}

export function toBase64(bytes: Uint8Array): string {
  let binary = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

export function fromBase64(b64: string): Uint8Array {
  const binary = atob(b64);
  const out = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    out[i] = binary.charCodeAt(i);
  }
  return out;
}

export function toHex(bytes: Uint8Array): string {
  return Array.from(bytes)
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

/** Non-reversible short fingerprint of key material safe to display in the Ratchet Visualizer. */
export function keyFingerprint(key: Uint8Array | null | undefined): string {
  if (!key || key.length === 0) return '—';
  const digest = sha256(concatBytes(new TextEncoder().encode('viz:'), key));
  return toHex(digest.subarray(0, 6)).toUpperCase();
}

export function randomId(len = 12): string {
  const buf = new Uint8Array(Math.ceil(len / 2));
  globalThis.crypto.getRandomValues(buf);
  return toHex(buf).slice(0, len);
}

export function generateEd25519Keypair() {
  const secretKey = ed25519.utils.randomPrivateKey();
  const publicKey = ed25519.getPublicKey(secretKey);
  return { secretKey, publicKey };
}

export function generateX25519Keypair() {
  const secretKey = x25519.utils.randomPrivateKey();
  const publicKey = x25519.getPublicKey(secretKey);
  return { secretKey, publicKey };
}

export function generateMlKem768Keypair() {
  return ml_kem768.keygen();
}

export function x25519Exchange(secretKey: Uint8Array, peerPublicKey: Uint8Array): Uint8Array {
  return x25519.getSharedSecret(secretKey, peerPublicKey);
}

export function ed25519Sign(secretKey: Uint8Array, message: Uint8Array): Uint8Array {
  return ed25519.sign(message, secretKey);
}

export function ed25519Verify(publicKey: Uint8Array, message: Uint8Array, signature: Uint8Array): boolean {
  try {
    return ed25519.verify(signature, message, publicKey);
  } catch {
    return false;
  }
}

export function mlKem768Encapsulate(publicKey: Uint8Array) {
  return ml_kem768.encapsulate(publicKey);
}

export function mlKem768Decapsulate(cipherText: Uint8Array, secretKey: Uint8Array): Uint8Array {
  return ml_kem768.decapsulate(cipherText, secretKey);
}

export function hkdfSha256(salt: Uint8Array, ikm: Uint8Array, info: Uint8Array, length: number): Uint8Array {
  return hkdf(sha256, ikm, salt, info, length);
}

export function kdfRk(rk: Uint8Array, dhOut: Uint8Array): [Uint8Array, Uint8Array] {
  const out = hkdfSha256(rk, dhOut, INFO_DR_RK, 64);
  return [out.slice(0, 32), out.slice(32, 64)];
}

export function kdfRkPq(rk: Uint8Array, pqSs: Uint8Array): [Uint8Array, Uint8Array] {
  const out = hkdfSha256(rk, pqSs, INFO_DR_PQ_REKEY, 64);
  return [out.slice(0, 32), out.slice(32, 64)];
}

export function kdfCkPq(ck: Uint8Array, pqSs: Uint8Array): Uint8Array {
  return hkdfSha256(ck, pqSs, INFO_DR_PQ_CHAIN, 32);
}

export function kdfCk(ck: Uint8Array): { nextCk: Uint8Array; msgKey: Uint8Array; nonce: Uint8Array } {
  const nextCk = hmac(sha256, ck, new Uint8Array([0x02]));
  const mkSeed = hmac(sha256, ck, new Uint8Array([0x01]));
  const material = hkdfSha256(new Uint8Array(32), mkSeed, INFO_DR_MSG, 44);
  return {
    nextCk,
    msgKey: material.slice(0, 32),
    nonce: material.slice(32, 44),
  };
}

/** Deterministic 60-digit Safety Number matching Python's compute_safety_number() bit-for-bit. */
export function computeSafetyNumber(ikSignA: Uint8Array, ikSignB: Uint8Array): string {
  let first = ikSignA;
  let second = ikSignB;
  for (let i = 0; i < Math.min(ikSignA.length, ikSignB.length); i++) {
    if (ikSignA[i] !== ikSignB[i]) {
      if (ikSignA[i] > ikSignB[i]) {
        first = ikSignB;
        second = ikSignA;
      }
      break;
    }
  }
  const base = sha256(concatBytes(PREFIX_SAFETY, first, second));
  const groups: string[] = [];
  for (let i = 0; i < 12; i++) {
    const digest = sha256(concatBytes(base, new Uint8Array([i])));
    const view = new DataView(digest.buffer, digest.byteOffset, 4);
    const val = view.getUint32(0, false) % 100000;
    groups.push(val.toString().padStart(5, '0'));
  }
  return groups.join(' ');
}

export function buildAad(params: {
  sessionId: string;
  sender: string;
  recipient: string;
  envelopeType: string;
  dhPubB64: string;
  prevChainLen: number;
  msgNum: number;
  pqRekeyPubB64?: string | null;
  pqCiphertextB64?: string | null;
}): Uint8Array {
  const pqCtHash = params.pqCiphertextB64 ? toHex(sha256(fromBase64(params.pqCiphertextB64))) : '';
  const canonical =
    `AegisPQ-v1|${params.sessionId}|${params.sender}|${params.recipient}|${params.envelopeType}|` +
    `${params.dhPubB64}|${params.prevChainLen}|${params.msgNum}|${params.pqRekeyPubB64 || ''}|${pqCtHash}`;
  return new TextEncoder().encode(canonical);
}

function toArrayBuffer(bytes: Uint8Array): ArrayBuffer {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  return copy.buffer;
}

export async function aes256GcmEncrypt(
  keyBytes: Uint8Array,
  nonceBytes: Uint8Array,
  plaintextBytes: Uint8Array,
  aadBytes: Uint8Array,
): Promise<Uint8Array> {
  const key = await globalThis.crypto.subtle.importKey(
    'raw',
    toArrayBuffer(keyBytes),
    { name: 'AES-GCM' },
    false,
    ['encrypt'],
  );
  const encrypted = await globalThis.crypto.subtle.encrypt(
    {
      name: 'AES-GCM',
      iv: toArrayBuffer(nonceBytes),
      additionalData: toArrayBuffer(aadBytes),
      tagLength: 128,
    },
    key,
    toArrayBuffer(plaintextBytes),
  );
  return new Uint8Array(encrypted);
}

export async function aes256GcmDecrypt(
  keyBytes: Uint8Array,
  nonceBytes: Uint8Array,
  ciphertextBytes: Uint8Array,
  aadBytes: Uint8Array,
): Promise<Uint8Array> {
  const key = await globalThis.crypto.subtle.importKey(
    'raw',
    toArrayBuffer(keyBytes),
    { name: 'AES-GCM' },
    false,
    ['decrypt'],
  );
  try {
    const decrypted = await globalThis.crypto.subtle.decrypt(
      {
        name: 'AES-GCM',
        iv: toArrayBuffer(nonceBytes),
        additionalData: toArrayBuffer(aadBytes),
        tagLength: 128,
      },
      key,
      toArrayBuffer(ciphertextBytes),
    );
    return new Uint8Array(decrypted);
  } catch {
    throw new TamperDetectedError(
      'AES-256-GCM authentication tag failed — ciphertext or AAD header was tampered in transit!',
    );
  }
}
