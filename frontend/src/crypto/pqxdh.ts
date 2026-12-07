import {
  DOMAIN_IK_DH,
  DOMAIN_SPK_DH,
  DOMAIN_SPK_PQ,
  INFO_PQXDH_RK,
  SignatureVerificationError,
  concatBytes,
  ed25519Sign,
  ed25519Verify,
  fromBase64,
  generateEd25519Keypair,
  generateMlKem768Keypair,
  generateX25519Keypair,
  hkdfSha256,
  mlKem768Decapsulate,
  mlKem768Encapsulate,
  toBase64,
  toHex,
  x25519Exchange,
} from './primitives';
import { sha256 } from '@noble/hashes/sha2';
import type { HandshakeMetadata, PreKeyBundle } from './types';

export interface LocalIdentity {
  username: string;
  ikSign: { secretKey: Uint8Array; publicKey: Uint8Array };
  ikDh: { secretKey: Uint8Array; publicKey: Uint8Array };
  spkDh: { secretKey: Uint8Array; publicKey: Uint8Array };
  spkPq: { secretKey: Uint8Array; publicKey: Uint8Array };
  fingerprint: string;
}

export function generateLocalIdentity(username: string): LocalIdentity {
  const ikSign = generateEd25519Keypair();
  const ikDh = generateX25519Keypair();
  const spkDh = generateX25519Keypair();
  const spkPq = generateMlKem768Keypair();
  const fingerprint = toHex(sha256(ikSign.publicKey).subarray(0, 8)).toUpperCase();

  return { username, ikSign, ikDh, spkDh, spkPq, fingerprint };
}

export function exportPublicPreKeyBundle(id: LocalIdentity): PreKeyBundle {
  const ikDhSig = ed25519Sign(id.ikSign.secretKey, concatBytes(DOMAIN_IK_DH, id.ikDh.publicKey));
  const spkDhSig = ed25519Sign(id.ikSign.secretKey, concatBytes(DOMAIN_SPK_DH, id.spkDh.publicKey));
  const spkPqSig = ed25519Sign(id.ikSign.secretKey, concatBytes(DOMAIN_SPK_PQ, id.spkPq.publicKey));

  return {
    username: id.username,
    identity_sign_pub: toBase64(id.ikSign.publicKey),
    identity_dh_pub: toBase64(id.ikDh.publicKey),
    identity_dh_sig: toBase64(ikDhSig),
    signed_prekey_dh_pub: toBase64(id.spkDh.publicKey),
    signed_prekey_dh_sig: toBase64(spkDhSig),
    signed_prekey_pq_pub: toBase64(id.spkPq.publicKey),
    signed_prekey_pq_sig: toBase64(spkPqSig),
  };
}

/** Local Zero-Trust signature verification on a peer's Pre-Key Bundle. */
export function verifyRemotePreKeyBundle(bundle: PreKeyBundle): void {
  const ikSignPub = fromBase64(bundle.identity_sign_pub);
  const ikDhPub = fromBase64(bundle.identity_dh_pub);
  const spkDhPub = fromBase64(bundle.signed_prekey_dh_pub);
  const spkPqPub = fromBase64(bundle.signed_prekey_pq_pub);

  if (ikSignPub.length !== 32 || ikDhPub.length !== 32 || spkDhPub.length !== 32 || spkPqPub.length !== 1184) {
    throw new SignatureVerificationError('MITM Alert: Peer pre-key bundle has invalid key lengths!');
  }

  const checks: Array<[string, Uint8Array, Uint8Array]> = [
    ['identity_dh_sig', fromBase64(bundle.identity_dh_sig), concatBytes(DOMAIN_IK_DH, ikDhPub)],
    ['signed_prekey_dh_sig', fromBase64(bundle.signed_prekey_dh_sig), concatBytes(DOMAIN_SPK_DH, spkDhPub)],
    ['signed_prekey_pq_sig', fromBase64(bundle.signed_prekey_pq_sig), concatBytes(DOMAIN_SPK_PQ, spkPqPub)],
  ];

  for (const [name, sig, payload] of checks) {
    if (!ed25519Verify(ikSignPub, payload, sig)) {
      throw new SignatureVerificationError(
        `MITM Blocked: Ed25519 verification failed for ${name} on ${bundle.username}'s bundle! Relay may have swapped keys.`,
      );
    }
  }
}

export interface PqxdhInitiateResult {
  initialRootKey: Uint8Array;
  handshakeMetadata: HandshakeMetadata;
  peerIkSignPub: Uint8Array;
  peerSpkDhPub: Uint8Array;
  peerSpkPqPub: Uint8Array;
}

/** Initiator (Alice) side of Hybrid PQXDH (3x X25519 + ML-KEM-768). */
export function pqxdhInitiate(localId: LocalIdentity, peerBundle: PreKeyBundle): PqxdhInitiateResult {
  verifyRemotePreKeyBundle(peerBundle);

  const peerIkSignPub = fromBase64(peerBundle.identity_sign_pub);
  const peerIkDhPub = fromBase64(peerBundle.identity_dh_pub);
  const peerSpkDhPub = fromBase64(peerBundle.signed_prekey_dh_pub);
  const peerSpkPqPub = fromBase64(peerBundle.signed_prekey_pq_pub);

  const ek = generateX25519Keypair();
  const dh1 = x25519Exchange(localId.ikDh.secretKey, peerSpkDhPub);
  const dh2 = x25519Exchange(ek.secretKey, peerIkDhPub);
  const dh3 = x25519Exchange(ek.secretKey, peerSpkDhPub);
  const { cipherText: pqCt, sharedSecret: pqSs } = mlKem768Encapsulate(peerSpkPqPub);

  const ikm = concatBytes(dh1, dh2, dh3, pqSs);
  const initialRootKey = hkdfSha256(new Uint8Array(32), ikm, INFO_PQXDH_RK, 32);

  return {
    initialRootKey,
    peerIkSignPub,
    peerSpkDhPub,
    peerSpkPqPub,
    handshakeMetadata: {
      sender_identity_sign_pub: toBase64(localId.ikSign.publicKey),
      sender_identity_dh_pub: toBase64(localId.ikDh.publicKey),
      sender_ephemeral_dh_pub: toBase64(ek.publicKey),
      pq_ciphertext: toBase64(pqCt),
    },
  };
}

/** Responder (Bob) side of Hybrid PQXDH. */
export function pqxdhAccept(localId: LocalIdentity, handshake: HandshakeMetadata): {
  initialRootKey: Uint8Array;
  peerIkSignPub: Uint8Array;
} {
  const peerIkSignPub = fromBase64(handshake.sender_identity_sign_pub);
  const peerIkDhPub = fromBase64(handshake.sender_identity_dh_pub);
  const peerEkDhPub = fromBase64(handshake.sender_ephemeral_dh_pub);
  const pqCt = fromBase64(handshake.pq_ciphertext);

  const dh1 = x25519Exchange(localId.spkDh.secretKey, peerIkDhPub);
  const dh2 = x25519Exchange(localId.ikDh.secretKey, peerEkDhPub);
  const dh3 = x25519Exchange(localId.spkDh.secretKey, peerEkDhPub);
  const pqSs = mlKem768Decapsulate(pqCt, localId.spkPq.secretKey);

  const ikm = concatBytes(dh1, dh2, dh3, pqSs);
  const initialRootKey = hkdfSha256(new Uint8Array(32), ikm, INFO_PQXDH_RK, 32);

  return { initialRootKey, peerIkSignPub };
}
