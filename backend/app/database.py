"""SQLite persistence for public pre-key bundles and queued offline envelopes."""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Optional

from .models import EncryptedEnvelope, PreKeyBundleUpload


class KeyDirectoryDB:
    """Stores ONLY public pre-key bundles and opaque encrypted envelopes."""

    def __init__(self, db_path: str | Path = "aegispq_relay.db") -> None:
        self._db_path = str(db_path)
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    identity_sign_pub TEXT NOT NULL,
                    identity_dh_pub TEXT NOT NULL,
                    identity_dh_sig TEXT NOT NULL,
                    signed_prekey_dh_pub TEXT NOT NULL,
                    signed_prekey_dh_sig TEXT NOT NULL,
                    signed_prekey_pq_pub TEXT NOT NULL,
                    signed_prekey_pq_sig TEXT NOT NULL,
                    identity_fingerprint TEXT NOT NULL,
                    registered_at REAL NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS offline_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipient TEXT NOT NULL,
                    envelope_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )

    def upsert_bundle(self, bundle: PreKeyBundleUpload, fingerprint: str) -> float:
        now = time.time()
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO users (
                    username, identity_sign_pub, identity_dh_pub, identity_dh_sig,
                    signed_prekey_dh_pub, signed_prekey_dh_sig,
                    signed_prekey_pq_pub, signed_prekey_pq_sig,
                    identity_fingerprint, registered_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                    identity_sign_pub = excluded.identity_sign_pub,
                    identity_dh_pub = excluded.identity_dh_pub,
                    identity_dh_sig = excluded.identity_dh_sig,
                    signed_prekey_dh_pub = excluded.signed_prekey_dh_pub,
                    signed_prekey_dh_sig = excluded.signed_prekey_dh_sig,
                    signed_prekey_pq_pub = excluded.signed_prekey_pq_pub,
                    signed_prekey_pq_sig = excluded.signed_prekey_pq_sig,
                    identity_fingerprint = excluded.identity_fingerprint,
                    registered_at = excluded.registered_at
                """,
                (
                    bundle.username,
                    bundle.identity_sign_pub,
                    bundle.identity_dh_pub,
                    bundle.identity_dh_sig,
                    bundle.signed_prekey_dh_pub,
                    bundle.signed_prekey_dh_sig,
                    bundle.signed_prekey_pq_pub,
                    bundle.signed_prekey_pq_sig,
                    fingerprint,
                    now,
                ),
            )
        return now

    def get_bundle(self, username: str) -> Optional[dict]:
        row = self._conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return dict(row) if row else None

    def list_users(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT username, identity_fingerprint, registered_at FROM users ORDER BY registered_at ASC"
        ).fetchall()
        return [dict(r) for r in rows]

    def enqueue_envelope(self, recipient: str, envelope: EncryptedEnvelope) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO offline_queue (recipient, envelope_json, created_at) VALUES (?, ?, ?)",
                (recipient, envelope.model_dump_json(), time.time()),
            )

    def drain_envelopes(self, recipient: str) -> list[dict]:
        rows = self._conn.execute(
            "SELECT id, envelope_json FROM offline_queue WHERE recipient = ? ORDER BY id ASC",
            (recipient,),
        ).fetchall()
        if not rows:
            return []
        ids = [r["id"] for r in rows]
        with self._conn:
            placeholders = ",".join("?" for _ in ids)
            self._conn.execute(
                f"DELETE FROM offline_queue WHERE id IN ({placeholders})", ids
            )
        return [json.loads(r["envelope_json"]) for r in rows]

    def reset(self) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM users")
            self._conn.execute("DELETE FROM offline_queue")

    def close(self) -> None:
        self._conn.close()
