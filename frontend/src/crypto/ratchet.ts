import {
  AegisCryptoError,
  ReplayAttackError,
  aes256GcmDecrypt,
  aes256GcmEncrypt,
  buildAad,
  bytesEqual,
  computeSafetyNumber,
  fromBase64,
  generateX25519Keypair,
  kdfCk,
  kdfCkPq,
  kdfRk,
  kdfRkPq,
  keyFingerprint,
  mlKem768Decapsulate,
  mlKem768Encapsulate,
  randomId,
  toBase64,
  x25519Exchange,
} from './primitives';
import { type LocalIdentity, pqxdhAccept, pqxdhInitiate } from './pqxdh';
import type {
  EncryptedEnvelope,
  EnvelopeType,
  HandshakeMetadata,
  PreKeyBundle,
  RatchetSnapshot,
  RatchetStepEvent,
} from './types';

const MAX_SKIP = 50;

export class DoubleRatchetSession {
  readonly sessionId: string;
  readonly localUser: string;
  readonly peerUser: string;
  readonly safetyNumber: string;

  private rootKey: Uint8Array;
  private dhs: { secretKey: Uint8Array; publicKey: Uint8Array };
  private dhrPub: Uint8Array | null;
  private cks: Uint8Array | null;
  private ckr: Uint8Array | null;
  private ns = 0;
  private nr = 0;
  private pn = 0;
  private dhRatchetCount = 0;
  private pqRekeyCount = 0;
  private lastMsgKeyTag = '—';

  private pendingHandshake: HandshakeMetadata | null;
  private localPqPub: Uint8Array;
  private localPqPriv: Uint8Array;
  private peerPqPub: Uint8Array | null;

  private mkSkipped = new Map<string, { msgKey: Uint8Array; nonce: Uint8Array }>();
  private seenMessages = new Set<string>();
  private history: RatchetStepEvent[] = [];

  private constructor(params: {
    sessionId: string;
    localUser: string;
    peerUser: string;
    safetyNumber: string;
    rootKey: Uint8Array;
    dhs: { secretKey: Uint8Array; publicKey: Uint8Array };
    dhrPub: Uint8Array | null;
    cks: Uint8Array | null;
    ckr: Uint8Array | null;
    pendingHandshake: HandshakeMetadata | null;
    localPqPub: Uint8Array;
    localPqPriv: Uint8Array;
    peerPqPub: Uint8Array | null;
  }) {
    this.sessionId = params.sessionId;
    this.localUser = params.localUser;
    this.peerUser = params.peerUser;
    this.safetyNumber = params.safetyNumber;
    this.rootKey = params.rootKey;
    this.dhs = params.dhs;
    this.dhrPub = params.dhrPub;
    this.cks = params.cks;
    this.ckr = params.ckr;
    this.pendingHandshake = params.pendingHandshake;
    this.localPqPub = params.localPqPub;
    this.localPqPriv = params.localPqPriv;
    this.peerPqPub = params.peerPqPub;
  }

  static initiate(localId: LocalIdentity, peerBundle: PreKeyBundle): DoubleRatchetSession {
    const res = pqxdhInitiate(localId, peerBundle);
    const dhs = generateX25519Keypair();
    const [rk1, cks] = kdfRk(res.initialRootKey, x25519Exchange(dhs.secretKey, res.peerSpkDhPub));
    const safetyNumber = computeSafetyNumber(localId.ikSign.publicKey, res.peerIkSignPub);

    const session = new DoubleRatchetSession({
      sessionId: randomId(16),
      localUser: localId.username,
      peerUser: peerBundle.username,
      safetyNumber,
      rootKey: rk1,
      dhs,
      dhrPub: res.peerSpkDhPub,
      cks,
      ckr: null,
      pendingHandshake: res.handshakeMetadata,
      localPqPub: localId.spkPq.publicKey,
      localPqPriv: localId.spkPq.secretKey,
      peerPqPub: res.peerSpkPqPub,
    });
    session.pqRekeyCount = 1;
    session.dhRatchetCount = 1;
    session.recordEvent('pqxdh_init', 'PQXDH Hybrid Handshake (3×X25519 + ML-KEM-768)');
    return session;
  }

  static async acceptFromEnvelope(
    localId: LocalIdentity,
    envelope: EncryptedEnvelope,
  ): Promise<{ session: DoubleRatchetSession; plaintext: string }> {
    if (!envelope.handshake) {
      throw new AegisCryptoError('Initial envelope missing PQXDH handshake metadata');
    }
    const { initialRootKey, peerIkSignPub } = pqxdhAccept(localId, envelope.handshake);
    const safetyNumber = computeSafetyNumber(localId.ikSign.publicKey, peerIkSignPub);

    const session = new DoubleRatchetSession({
      sessionId: envelope.session_id,
      localUser: localId.username,
      peerUser: envelope.sender,
      safetyNumber,
      rootKey: initialRootKey,
      dhs: localId.spkDh,
      dhrPub: null,
      cks: null,
      ckr: null,
      pendingHandshake: null,
      localPqPub: localId.spkPq.publicKey,
      localPqPriv: localId.spkPq.secretKey,
      peerPqPub: envelope.header.pq_rekey_pub ? fromBase64(envelope.header.pq_rekey_pub) : null,
    });
    session.pqRekeyCount = 1;
    session.recordEvent('pqxdh_init', 'PQXDH Accepted (ML-KEM-768 Decapsulated)');

    const plaintext = await session.decrypt(envelope);
    return { session, plaintext };
  }

  private recordEvent(kind: RatchetStepEvent['kind'], label: string, msgKeyTag?: string) {
    this.history.unshift({
      id: randomId(8),
      timestamp: Date.now(),
      kind,
      label,
      rootKeyTag: keyFingerprint(this.rootKey),
      chainKeyTag: keyFingerprint(kind === 'symmetric_recv' ? this.ckr : this.cks ?? this.ckr),
      msgKeyTag,
    });
    if (this.history.length > 30) {
      this.history.pop();
    }
  }

  recordBlockedAttack(label: string) {
    this.recordEvent('attack_blocked', label);
  }

  getSnapshot(): RatchetSnapshot {
    return {
      sessionId: this.sessionId,
      localUser: this.localUser,
      peerUser: this.peerUser,
      safetyNumber: this.safetyNumber,
      rootKeyTag: keyFingerprint(this.rootKey),
      sendingChainTag: keyFingerprint(this.cks),
      receivingChainTag: keyFingerprint(this.ckr),
      lastMessageKeyTag: this.lastMsgKeyTag,
      localDhPubTag: keyFingerprint(this.dhs.publicKey),
      remoteDhPubTag: keyFingerprint(this.dhrPub),
      ns: this.ns,
      nr: this.nr,
      pn: this.pn,
      dhRatchetCount: this.dhRatchetCount,
      pqRekeyCount: this.pqRekeyCount,
      seenMessageCount: this.seenMessages.size,
      history: [...this.history],
    };
  }

  async encrypt(plaintext: string, options?: { triggerPqRekey?: boolean }): Promise<EncryptedEnvelope> {
    let handshakeMeta: HandshakeMetadata | null = null;
    let envelopeType: EnvelopeType = 'ratchet_message';

    if (this.pendingHandshake) {
      handshakeMeta = this.pendingHandshake;
      this.pendingHandshake = null;
      envelopeType = 'handshake_message';
    } else if (options?.triggerPqRekey && this.peerPqPub && this.dhrPub) {
      const { cipherText: pqCt, sharedSecret: pqSs } = mlKem768Encapsulate(this.peerPqPub);
      if (this.ns === 0) {
        [this.rootKey, this.cks] = kdfRkPq(this.rootKey, pqSs);
      } else {
        if (!this.cks) throw new AegisCryptoError('Sending chain key not initialized');
        this.cks = kdfCkPq(this.cks, pqSs);
      }
      this.pqRekeyCount += 1;
      envelopeType = 'pq_rekey_message';
      handshakeMeta = {
        sender_identity_sign_pub: '',
        sender_identity_dh_pub: '',
        sender_ephemeral_dh_pub: toBase64(this.dhs.publicKey),
        pq_ciphertext: toBase64(pqCt),
      };
      this.recordEvent('pq_rekey', 'ML-KEM-768 PQ Re-Key Encapsulation (+1,088B)');
    }

    if (!this.cks) {
      throw new AegisCryptoError('Sending chain key not initialized');
    }

    const { nextCk, msgKey, nonce } = kdfCk(this.cks);
    this.cks = nextCk;
    const msgNum = this.ns;
    this.ns += 1;
    this.lastMsgKeyTag = keyFingerprint(msgKey);

    const dhPubB64 = toBase64(this.dhs.publicKey);
    const pqRekeyPubB64 =
      envelopeType === 'handshake_message' || envelopeType === 'pq_rekey_message'
        ? toBase64(this.localPqPub)
        : null;
    const pqCtB64 = handshakeMeta?.pq_ciphertext ?? null;

    const aad = buildAad({
      sessionId: this.sessionId,
      sender: this.localUser,
      recipient: this.peerUser,
      envelopeType,
      dhPubB64,
      prevChainLen: this.pn,
      msgNum,
      pqRekeyPubB64,
      pqCiphertextB64: pqCtB64,
    });

    const ciphertext = await aes256GcmEncrypt(
      msgKey,
      nonce,
      new TextEncoder().encode(plaintext),
      aad,
    );

    this.recordEvent('symmetric_send', `Send Ratchet #${msgNum} (AES-256-GCM)`, this.lastMsgKeyTag);

    return {
      id: randomId(12),
      session_id: this.sessionId,
      sender: this.localUser,
      recipient: this.peerUser,
      timestamp: Date.now() / 1000,
      envelope_type: envelopeType,
      header: {
        dh_pub: dhPubB64,
        prev_chain_len: this.pn,
        msg_num: msgNum,
        pq_rekey_pub: pqRekeyPubB64,
      },
      handshake: handshakeMeta,
      nonce: toBase64(nonce),
      ciphertext: toBase64(ciphertext),
    };
  }

  private skipMessageKeys(until: number) {
    if (!this.ckr || !this.dhrPub) return;
    if (this.nr + MAX_SKIP < until) {
      throw new AegisCryptoError('Too many skipped messages');
    }
    const dhrB64 = toBase64(this.dhrPub);
    while (this.nr < until) {
      const { nextCk, msgKey, nonce } = kdfCk(this.ckr);
      this.ckr = nextCk;
      this.mkSkipped.set(`${dhrB64}:${this.nr}`, { msgKey, nonce });
      this.nr += 1;
    }
  }

  private dhRatchet(peerDhPub: Uint8Array, pqSs: Uint8Array | null) {
    this.pn = this.ns;
    this.ns = 0;
    this.nr = 0;
    this.dhrPub = peerDhPub;

    [this.rootKey, this.ckr] = kdfRk(this.rootKey, x25519Exchange(this.dhs.secretKey, peerDhPub));
    if (pqSs) {
      [this.rootKey, this.ckr] = kdfRkPq(this.rootKey, pqSs);
      this.pqRekeyCount += 1;
    }

    this.dhs = generateX25519Keypair();
    [this.rootKey, this.cks] = kdfRk(this.rootKey, x25519Exchange(this.dhs.secretKey, peerDhPub));
    this.dhRatchetCount += 1;
    this.recordEvent(
      pqSs ? 'pq_rekey' : 'dh_ratchet',
      pqSs ? 'DH + ML-KEM-768 PQ Ratchet Step' : `X25519 DH Ratchet Step #${this.dhRatchetCount}`,
    );
  }

  async decrypt(envelope: EncryptedEnvelope): Promise<string> {
    const { dh_pub: dhPubB64, msg_num: msgNum, prev_chain_len: prevChainLen, pq_rekey_pub: pqRekeyPubB64 } =
      envelope.header;
    const pqCtB64 = envelope.handshake?.pq_ciphertext ?? null;
    const msgKeyId = `${dhPubB64}:${msgNum}`;

    if (this.seenMessages.has(msgKeyId)) {
      this.recordBlockedAttack(`Replay blocked (msg #${msgNum})`);
      throw new ReplayAttackError(
        `Replay attack blocked: message #${msgNum} for ratchet key ${dhPubB64.slice(0, 10)}... was already decrypted.`,
      );
    }

    const aad = buildAad({
      sessionId: envelope.session_id,
      sender: envelope.sender,
      recipient: envelope.recipient,
      envelopeType: envelope.envelope_type,
      dhPubB64,
      prevChainLen,
      msgNum,
      pqRekeyPubB64,
      pqCiphertextB64: pqCtB64,
    });
    const ctBytes = fromBase64(envelope.ciphertext);

    // 1. Out-of-order skipped message key lookup
    const skipped = this.mkSkipped.get(msgKeyId);
    if (skipped) {
      const pt = await aes256GcmDecrypt(skipped.msgKey, skipped.nonce, ctBytes, aad);
      this.mkSkipped.delete(msgKeyId);
      this.seenMessages.add(msgKeyId);
      this.lastMsgKeyTag = keyFingerprint(skipped.msgKey);
      this.recordEvent('symmetric_recv', `Recv Out-of-Order #${msgNum}`, this.lastMsgKeyTag);
      return new TextDecoder().decode(pt);
    }

    // Snapshot mutable state so tampered packets CANNOT corrupt ratchet state
    const snap = {
      rootKey: this.rootKey,
      dhs: this.dhs,
      dhrPub: this.dhrPub,
      cks: this.cks,
      ckr: this.ckr,
      ns: this.ns,
      nr: this.nr,
      pn: this.pn,
      dhRatchetCount: this.dhRatchetCount,
      pqRekeyCount: this.pqRekeyCount,
      mkSkipped: new Map(this.mkSkipped),
      history: [...this.history],
    };

    try {
      const peerDhBytes = fromBase64(dhPubB64);
      let pqSs: Uint8Array | null = null;
      if (envelope.envelope_type === 'pq_rekey_message' && pqCtB64) {
        pqSs = mlKem768Decapsulate(fromBase64(pqCtB64), this.localPqPriv);
      }

      let didDhRatchet = false;
      if (!bytesEqual(this.dhrPub, peerDhBytes)) {
        this.skipMessageKeys(prevChainLen);
        this.dhRatchet(peerDhBytes, pqSs);
        didDhRatchet = true;
      }

      this.skipMessageKeys(msgNum);
      if (!this.ckr) {
        throw new AegisCryptoError('Receiving chain key not initialized');
      }

      if (!didDhRatchet && pqSs) {
        this.ckr = kdfCkPq(this.ckr, pqSs);
        this.pqRekeyCount += 1;
        this.recordEvent('pq_rekey', 'Mid-Turn ML-KEM-768 PQ Decapsulation');
      }

      const { nextCk, msgKey, nonce } = kdfCk(this.ckr);
      this.ckr = nextCk;
      this.nr += 1;

      const pt = await aes256GcmDecrypt(msgKey, nonce, ctBytes, aad);
      if (pqRekeyPubB64) {
        this.peerPqPub = fromBase64(pqRekeyPubB64);
      }
      this.seenMessages.add(msgKeyId);
      this.lastMsgKeyTag = keyFingerprint(msgKey);
      this.recordEvent('symmetric_recv', `Recv Ratchet #${msgNum} (AES-256-GCM)`, this.lastMsgKeyTag);
      return new TextDecoder().decode(pt);
    } catch (err) {
      // Roll back state cleanly on any tamper/auth error
      this.rootKey = snap.rootKey;
      this.dhs = snap.dhs;
      this.dhrPub = snap.dhrPub;
      this.cks = snap.cks;
      this.ckr = snap.ckr;
      this.ns = snap.ns;
      this.nr = snap.nr;
      this.pn = snap.pn;
      this.dhRatchetCount = snap.dhRatchetCount;
      this.pqRekeyCount = snap.pqRekeyCount;
      this.mkSkipped = snap.mkSkipped;
      this.history = snap.history;
      this.recordBlockedAttack('Tampered packet rejected (AES-256-GCM tag failed)');
      throw err;
    }
  }
}
