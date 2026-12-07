import { describe, expect, it } from 'vitest';
import { exportPublicPreKeyBundle, generateLocalIdentity } from './pqxdh';
import {
  ReplayAttackError,
  SignatureVerificationError,
  TamperDetectedError,
  fromBase64,
  toBase64,
} from './primitives';
import { DoubleRatchetSession } from './ratchet';
import {
  POISSON_CHAFF_RATE_HZ,
  padPayload,
  samplePoissonDelayMs,
  sealEnvelope,
  unpadPayload,
  unsealEnvelope,
} from './privacy';

describe('AegisPQ TypeScript Hybrid PQXDH + Double Ratchet', () => {
  it('completes PQXDH handshake, bidirectional Double Ratchet, and out-of-order decryption', async () => {
    const alice = generateLocalIdentity('alice');
    const bob = generateLocalIdentity('bob');

    const sAlice = DoubleRatchetSession.initiate(alice, exportPublicPreKeyBundle(bob));
    const env1 = await sAlice.encrypt('Hello from TypeScript ML-KEM-768!');
    expect(env1.envelope_type).toBe('handshake_message');
    expect(fromBase64(env1.handshake!.pq_ciphertext).length).toBe(1088);

    const { session: sBob, plaintext: pt1 } = await DoubleRatchetSession.acceptFromEnvelope(bob, env1);
    expect(pt1).toBe('Hello from TypeScript ML-KEM-768!');
    expect(sAlice.safetyNumber).toBe(sBob.safetyNumber);

    const env2 = await sBob.encrypt('Ratchet turn #1');
    expect(await sAlice.decrypt(env2)).toBe('Ratchet turn #1');

    // Out-of-order burst
    const env3 = await sAlice.encrypt('Burst #1');
    const env4 = await sAlice.encrypt('Burst #2');
    expect(await sBob.decrypt(env4)).toBe('Burst #2');
    expect(await sBob.decrypt(env3)).toBe('Burst #1');
  });

  it('supports mid-session ML-KEM-768 PQ re-keying (both turn-boundary and mid-burst)', async () => {
    const alice = generateLocalIdentity('alice');
    const bob = generateLocalIdentity('bob');

    const sAlice = DoubleRatchetSession.initiate(alice, exportPublicPreKeyBundle(bob));
    const env1 = await sAlice.encrypt('Init');
    const { session: sBob } = await DoubleRatchetSession.acceptFromEnvelope(bob, env1);

    const env2 = await sBob.encrypt('Reply');
    await sAlice.decrypt(env2);

    const rkBefore = sAlice.getSnapshot().rootKeyTag;
    const envRekey = await sAlice.encrypt('PQ Re-Key Turn!', { triggerPqRekey: true });
    expect(envRekey.envelope_type).toBe('pq_rekey_message');
    expect(sAlice.getSnapshot().rootKeyTag).not.toBe(rkBefore);
    expect(await sBob.decrypt(envRekey)).toBe('PQ Re-Key Turn!');

    // Mid-burst PQ re-key
    const envBurst = await sAlice.encrypt('Mid-burst PQ Re-Key!', { triggerPqRekey: true });
    expect(await sBob.decrypt(envBurst)).toBe('Mid-burst PQ Re-Key!');
  });

  it('blocks ciphertext tampering and rolls back ratchet state cleanly', async () => {
    const alice = generateLocalIdentity('alice');
    const bob = generateLocalIdentity('bob');

    const sAlice = DoubleRatchetSession.initiate(alice, exportPublicPreKeyBundle(bob));
    const env1 = await sAlice.encrypt('Init');
    const { session: sBob } = await DoubleRatchetSession.acceptFromEnvelope(bob, env1);

    const env2 = await sAlice.encrypt('Genuine payload');
    const tampered = structuredClone(env2);
    const ct = fromBase64(tampered.ciphertext);
    ct[Math.floor(ct.length / 2)] ^= 0x01;
    tampered.ciphertext = toBase64(ct);

    await expect(sBob.decrypt(tampered)).rejects.toThrow(TamperDetectedError);
    // Original envelope still decrypts after rollback
    expect(await sBob.decrypt(env2)).toBe('Genuine payload');
  });

  it('blocks AAD header tampering, replay attacks, and MITM pre-key swaps', async () => {
    const alice = generateLocalIdentity('alice');
    const bob = generateLocalIdentity('bob');

    // MITM key swap
    const badBundle = exportPublicPreKeyBundle(bob);
    const pqBytes = fromBase64(badBundle.signed_prekey_pq_pub);
    pqBytes[0] ^= 0xff;
    badBundle.signed_prekey_pq_pub = toBase64(pqBytes);
    expect(() => DoubleRatchetSession.initiate(alice, badBundle)).toThrow(SignatureVerificationError);

    // Valid handshake -> test AAD tamper + replay
    const sAlice = DoubleRatchetSession.initiate(alice, exportPublicPreKeyBundle(bob));
    const env1 = await sAlice.encrypt('First');
    const { session: sBob } = await DoubleRatchetSession.acceptFromEnvelope(bob, env1);

    // Replay env1
    await expect(sBob.decrypt(env1)).rejects.toThrow(ReplayAttackError);

    // AAD tamper on env2
    const env2 = await sAlice.encrypt('Second');
    const badHeader = structuredClone(env2);
    badHeader.header.msg_num += 1;
    await expect(sBob.decrypt(badHeader)).rejects.toThrow(TamperDetectedError);
  });

  it('supports Padmé / Fixed-Cell padding and PQ Sealed Sender with chaff indistinguishability', async () => {
    const alice = generateLocalIdentity('alice');
    const bob = generateLocalIdentity('bob');

    // Padmé & Fixed-Cell
    const raw = new TextEncoder().encode('Short reply');
    const padded = padPayload(raw, 'padme', 128);
    expect(padded.length).toBe(128);
    expect(new TextDecoder().decode(unpadPayload(padded, 'padme'))).toBe('Short reply');

    // PQ Sealed Sender (real vs decoy chaff -> identical ciphertext size & sender=null)
    const sAlice = DoubleRatchetSession.initiate(alice, exportPublicPreKeyBundle(bob));
    const inner = await sAlice.encrypt('Metadata-private message!');

    const sealedReal = await sealEnvelope({
      innerEnvelope: inner,
      recipient: 'bob',
      recipientSpkDhPub: bob.spkDh.publicKey,
      recipientSpkPqPub: bob.spkPq.publicKey,
      isChaff: false,
      paddingMode: 'fixed_cell',
      fixedCellBytes: 4096,
    });
    const sealedChaff = await sealEnvelope({
      innerEnvelope: null,
      recipient: 'bob',
      recipientSpkDhPub: bob.spkDh.publicKey,
      recipientSpkPqPub: bob.spkPq.publicKey,
      isChaff: true,
      paddingMode: 'fixed_cell',
      fixedCellBytes: 4096,
    });

    expect(sealedReal.sender).toBeNull();
    expect(sealedChaff.sender).toBeNull();
    expect(fromBase64(sealedReal.sealed_ciphertext).length).toBe(
      fromBase64(sealedChaff.sealed_ciphertext).length,
    );

    const unsealedReal = await unsealEnvelope(bob, sealedReal);
    expect(unsealedReal.isChaff).toBe(false);
    const { plaintext } = await DoubleRatchetSession.acceptFromEnvelope(bob, unsealedReal.envelope!);
    expect(plaintext).toBe('Metadata-private message!');

    const unsealedChaff = await unsealEnvelope(bob, sealedChaff);
    expect(unsealedChaff.isChaff).toBe(true);
    expect(unsealedChaff.envelope).toBeNull();

    // Tampered outer sealed shell rejected
    const badSealed = structuredClone(sealedReal);
    const ct = fromBase64(badSealed.sealed_ciphertext);
    ct[5] ^= 0x01;
    badSealed.sealed_ciphertext = toBase64(ct);
    await expect(unsealEnvelope(bob, badSealed)).rejects.toThrow(TamperDetectedError);
  });

  it('samples Exp(1.25 Hz) Poisson cover-traffic inter-arrival delays matching 800 ms mean', () => {
    // Deterministic LCG PRNG for reproducible test
    let seed = 42;
    const rng = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 0x100000000;
    };
    const samples: number[] = [];
    for (let i = 0; i < 4000; i++) {
      const d = samplePoissonDelayMs(POISSON_CHAFF_RATE_HZ, rng);
      expect(Number.isFinite(d)).toBe(true);
      expect(d).toBeGreaterThanOrEqual(120);
      samples.push(d);
    }
    const meanMs = samples.reduce((a, b) => a + b, 0) / samples.length;
    // Theoretical mean of max(120, Exp(1.25 Hz)) is ~812 ms
    expect(meanMs).toBeGreaterThan(750);
    expect(meanMs).toBeLessThan(880);
  });
});
