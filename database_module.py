"""
SQLite claim repository.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterator


CLAIM_STATUSES = {"queued", "processing", "succeeded", "failed"}


@dataclass(frozen=True)
class ClaimRecord:
    claim_id: str
    customer_id: str
    status: str
    audio_path: str
    image_paths: list[str]
    result_path: str | None
    tts_output_path: str | None
    error: str | None
    created_at: str
    updated_at: str

    def to_dict(self) -> dict:
        return {
            "claim_id": self.claim_id,
            "customer_id": self.customer_id,
            "status": self.status,
            "audio_path": self.audio_path,
            "image_paths": self.image_paths,
            "result_path": self.result_path,
            "tts_output_path": self.tts_output_path,
            "error": self.error,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class ClaimRepository:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS claims (
                    claim_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    audio_path TEXT NOT NULL,
                    image_paths TEXT NOT NULL,
                    result_path TEXT,
                    tts_output_path TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def create_claim(self, claim_id: str, customer_id: str, audio_path: str, image_paths: list[str]) -> ClaimRecord:
        now = _utc_now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO claims (
                    claim_id, customer_id, status, audio_path, image_paths,
                    result_path, tts_output_path, error, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, NULL, NULL, NULL, ?, ?)
                """,
                (claim_id, customer_id, "queued", audio_path, json.dumps(image_paths), now, now),
            )
            conn.commit()
        return self.get_claim(claim_id)

    def update_claim(
        self,
        claim_id: str,
        status: str,
        result_path: str | None = None,
        tts_output_path: str | None = None,
        error: str | None = None,
    ) -> ClaimRecord:
        if status not in CLAIM_STATUSES:
            raise ValueError(f"Unsupported claim status: {status}")
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE claims
                SET status = ?,
                    result_path = COALESCE(?, result_path),
                    tts_output_path = COALESCE(?, tts_output_path),
                    error = ?,
                    updated_at = ?
                WHERE claim_id = ?
                """,
                (status, result_path, tts_output_path, error, _utc_now(), claim_id),
            )
            conn.commit()
        return self.get_claim(claim_id)

    def get_claim(self, claim_id: str) -> ClaimRecord:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
        if row is None:
            raise KeyError(claim_id)
        return _record_from_row(row)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()


def _record_from_row(row: sqlite3.Row) -> ClaimRecord:
    return ClaimRecord(
        claim_id=row["claim_id"],
        customer_id=row["customer_id"],
        status=row["status"],
        audio_path=row["audio_path"],
        image_paths=json.loads(row["image_paths"]),
        result_path=row["result_path"],
        tts_output_path=row["tts_output_path"],
        error=row["error"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()
