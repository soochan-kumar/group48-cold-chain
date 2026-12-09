"""Group 48 cold-chain excursion and simulated batch quarantine coordinator."""
from __future__ import annotations

import json
import math
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager


class ColdChainCoordinator:
    """Small SQLite state machine. Release actions are simulated, never physical."""

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS batches(
                    batch_id TEXT PRIMARY KEY, product TEXT NOT NULL,
                    min_temp_c REAL NOT NULL, max_temp_c REAL NOT NULL,
                    status TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS readings(
                    id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id TEXT NOT NULL,
                    temperature_c REAL NOT NULL, observed_at TEXT NOT NULL,
                    in_range INTEGER NOT NULL,
                    FOREIGN KEY(batch_id) REFERENCES batches(batch_id)
                );
                CREATE TABLE IF NOT EXISTS incidents(
                    id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id TEXT NOT NULL,
                    reading_id INTEGER NOT NULL, reason TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(batch_id) REFERENCES batches(batch_id),
                    FOREIGN KEY(reading_id) REFERENCES readings(id)
                );
                CREATE TABLE IF NOT EXISTS dispositions(
                    id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id TEXT NOT NULL,
                    decision TEXT NOT NULL, reviewer TEXT NOT NULL, reason TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    FOREIGN KEY(batch_id) REFERENCES batches(batch_id)
                );
                CREATE TABLE IF NOT EXISTS conversations(
                    session_id TEXT PRIMARY KEY, active_batch TEXT,
                    pending_intent TEXT, pending_payload TEXT,
                    updated_at TEXT NOT NULL
                );
            """)
            # Keep databases created by earlier Phase I builds usable.
            columns = {row["name"] for row in db.execute("PRAGMA table_info(conversations)")}
            if "pending_intent" not in columns:
                db.execute("ALTER TABLE conversations ADD COLUMN pending_intent TEXT")
            if "pending_payload" not in columns:
                db.execute("ALTER TABLE conversations ADD COLUMN pending_payload TEXT")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.db_path)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            # Commit or roll back the transaction, then close the file handle.
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _batch_id(value: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9_-]", "", value).upper()[:40]
        if not cleaned:
            raise ValueError("Batch ID is required.")
        return cleaned

    def create_batch(self, batch_id: str, product: str, min_c: float, max_c: float) -> dict:
        batch_id = self._batch_id(batch_id)
        product = product.strip()
        if not product:
            raise ValueError("Product name is required.")
        min_c, max_c = float(min_c), float(max_c)
        if not math.isfinite(min_c) or not math.isfinite(max_c):
            raise ValueError("Temperature limits must be finite numbers.")
        if min_c >= max_c:
            raise ValueError("Minimum temperature must be lower than maximum temperature.")
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._db() as db:
            db.execute("INSERT INTO batches VALUES(?,?,?,?,?,?)",
                       (batch_id, product, float(min_c), float(max_c), "IN_TRANSIT", now))
        return self.batch(batch_id)

    def batch(self, batch_id: str) -> dict | None:
        batch_id = self._batch_id(batch_id)
        with self._db() as db:
            row = db.execute("SELECT * FROM batches WHERE batch_id=?", (batch_id,)).fetchone()
            if not row: return None
            result = dict(row)
            result["readings"] = [dict(x) for x in db.execute(
                "SELECT temperature_c, observed_at, in_range FROM readings WHERE batch_id=? ORDER BY id", (batch_id,))]
            result["incidents"] = [dict(x) for x in db.execute(
                "SELECT reason, created_at FROM incidents WHERE batch_id=? ORDER BY id", (batch_id,))]
            result["dispositions"] = [dict(x) for x in db.execute(
                "SELECT decision, reviewer, reason, recorded_at FROM dispositions WHERE batch_id=? ORDER BY id", (batch_id,))]
            return result

    def record_reading(self, batch_id: str, temp_c: float, observed_at: str | None = None) -> dict:
        batch_id = self._batch_id(batch_id)
        temp_c = float(temp_c)
        if not math.isfinite(temp_c):
            raise ValueError("Temperature must be a finite number.")
        if observed_at:
            try: observed_at = datetime.fromisoformat(observed_at).isoformat(timespec="seconds")
            except ValueError as e: raise ValueError("Timestamp must be ISO 8601, such as 2026-12-04T10:30:00.") from e
        else:
            observed_at = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._db() as db:
            batch = db.execute("SELECT * FROM batches WHERE batch_id=?", (batch_id,)).fetchone()
            if not batch: raise LookupError(f"Batch {batch_id} does not exist.")
            if batch["status"] in {"RELEASED_SIMULATED", "DISPOSED"}:
                raise ValueError(f"Batch {batch_id} is closed with status {batch['status']}.")
            in_range = batch["min_temp_c"] <= temp_c <= batch["max_temp_c"]
            cur = db.execute("INSERT INTO readings(batch_id,temperature_c,observed_at,in_range) VALUES(?,?,?,?)",
                             (batch_id, temp_c, observed_at, int(in_range)))
            if not in_range:
                reason = (f"Temperature {temp_c:g}°C is outside configured range "
                          f"{batch['min_temp_c']:g}°C to {batch['max_temp_c']:g}°C.")
                db.execute("INSERT INTO incidents(batch_id,reading_id,reason,created_at) VALUES(?,?,?,?)",
                           (batch_id, cur.lastrowid, reason, observed_at))
                db.execute("UPDATE batches SET status='QUARANTINED' WHERE batch_id=?", (batch_id,))
                status = "QUARANTINED"
            else:
                status = batch["status"]
        return {"batch_id": batch_id, "temperature_c": temp_c, "observed_at": observed_at,
                "in_range": in_range, "status": status,
                "message": "Reading is within the configured demo range." if in_range else
                "Excursion detected. Batch quarantined; release is blocked until disposition is recorded."}

    def record_disposition(self, batch_id: str, decision: str, reviewer: str, reason: str) -> dict:
        batch_id = self._batch_id(batch_id); decision = decision.strip().upper()
        if decision not in {"RELEASE", "DISPOSE", "HOLD"}:
            raise ValueError("Decision must be RELEASE, DISPOSE, or HOLD.")
        if not reviewer.strip() or not reason.strip():
            raise ValueError("A reviewer and reason are required to record disposition.")
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._db() as db:
            row = db.execute("SELECT status FROM batches WHERE batch_id=?", (batch_id,)).fetchone()
            if not row: raise LookupError(f"Batch {batch_id} does not exist.")
            if row["status"] != "QUARANTINED":
                raise ValueError("Disposition can be recorded only for a quarantined batch.")
            db.execute("INSERT INTO dispositions(batch_id,decision,reviewer,reason,recorded_at) VALUES(?,?,?,?,?)",
                       (batch_id, decision, reviewer.strip(), reason.strip(), now))
            new_status = {"RELEASE": "DISPOSITION_RECORDED", "DISPOSE": "DISPOSED", "HOLD": "QUARANTINED"}[decision]
            db.execute("UPDATE batches SET status=? WHERE batch_id=?", (new_status, batch_id))
        return {"batch_id": batch_id, "decision": decision, "status": new_status,
                "message": "Disposition recorded. Any release remains simulated in this prototype."}

    def release(self, batch_id: str, reviewer: str) -> dict:
        batch_id = self._batch_id(batch_id)
        if not reviewer.strip(): raise ValueError("Reviewer is required.")
        with self._db() as db:
            row = db.execute("SELECT status FROM batches WHERE batch_id=?", (batch_id,)).fetchone()
            if not row: raise LookupError(f"Batch {batch_id} does not exist.")
            disposition = db.execute("SELECT decision FROM dispositions WHERE batch_id=? ORDER BY id DESC LIMIT 1", (batch_id,)).fetchone()
            if not disposition:
                raise PermissionError("Release blocked: record a disposition before release.")
            if disposition["decision"] != "RELEASE" or row["status"] != "DISPOSITION_RECORDED":
                raise PermissionError("Release blocked: the latest disposition is not RELEASE.")
            db.execute("UPDATE batches SET status='RELEASED_SIMULATED' WHERE batch_id=?", (batch_id,))
        return {"batch_id": batch_id, "status": "RELEASED_SIMULATED", "reviewer": reviewer.strip(),
                "message": "Simulated release recorded after disposition. No physical release action occurred."}

    def _active_batch(self, session_id: str) -> str | None:
        with self._db() as db:
            row = db.execute("SELECT active_batch FROM conversations WHERE session_id=?", (session_id,)).fetchone()
            return row[0] if row else None

    def _set_active(self, session_id: str, batch_id: str) -> None:
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._db() as db:
            db.execute("""INSERT INTO conversations(session_id,active_batch,updated_at)
                VALUES(?,?,?) ON CONFLICT(session_id) DO UPDATE SET
                active_batch=excluded.active_batch,updated_at=excluded.updated_at""",
                       (session_id, batch_id, now))

    def _pending(self, session_id: str) -> tuple[str | None, dict]:
        with self._db() as db:
            row = db.execute("SELECT pending_intent,pending_payload FROM conversations WHERE session_id=?",
                             (session_id,)).fetchone()
        if not row or not row["pending_intent"]:
            return None, {}
        try:
            payload = json.loads(row["pending_payload"] or "{}")
        except (TypeError, json.JSONDecodeError):
            payload = {}
        return row["pending_intent"], payload

    def _set_pending(self, session_id: str, intent: str, payload: dict) -> None:
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._db() as db:
            db.execute("""INSERT INTO conversations(session_id,active_batch,pending_intent,pending_payload,updated_at)
                VALUES(?,NULL,?,?,?) ON CONFLICT(session_id) DO UPDATE SET
                pending_intent=excluded.pending_intent,pending_payload=excluded.pending_payload,
                updated_at=excluded.updated_at""",
                       (session_id, intent, json.dumps(payload), now))

    def _clear_pending(self, session_id: str) -> None:
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._db() as db:
            db.execute("UPDATE conversations SET pending_intent=NULL,pending_payload=NULL,updated_at=? WHERE session_id=?",
                       (now, session_id))

    @staticmethod
    def _create_slots(message: str) -> dict:
        slots: dict[str, str | float] = {}
        match = re.search(r"\bcreate\s+batch(?:\s+id)?\s+([\w-]+)", message, re.I)
        if match:
            slots["batch_id"] = match.group(1)
        match = re.search(r"\bproduct\s+(.+?)(?=\s+\b(?:min(?:imum)?|max(?:imum)?)\b|$)", message, re.I)
        if match:
            slots["product"] = match.group(1).strip(" .,:;\"'")
        for key, label in (("min_temp_c", r"min(?:imum)?"), ("max_temp_c", r"max(?:imum)?")):
            match = re.search(rf"\b{label}(?:\s+temp(?:erature)?)?\s*(?:is|=|of|:)?\s*(-?(?:\d+(?:\.\d*)?|\.\d+))", message, re.I)
            if match:
                slots[key] = float(match.group(1))
        return slots

    @staticmethod
    def _temperature_value(message: str, allow_bare: bool = False) -> float | None:
        match = re.search(r"\b(?:temperature|temp)(?:\s+reading)?\s*(?:(?:is|of)\s+|[=:]\s*)?(-?(?:\d+(?:\.\d*)?|\.\d+))\s*(?:°?\s*C)?", message, re.I)
        if not match and allow_bare:
            match = re.fullmatch(r"\s*(-?(?:\d+(?:\.\d*)?|\.\d+))\s*(?:°?\s*C)?\s*", message, re.I)
        return float(match.group(1)) if match else None

    @staticmethod
    def _batch_value(message: str) -> str | None:
        match = re.search(r"\bfor\s+(?:batch\s+)?([A-Za-z0-9_-]+)", message, re.I)
        if match:
            return match.group(1)
        match = re.fullmatch(r"\s*(?:batch(?:\s+id)?\s+)?([A-Za-z][A-Za-z0-9_-]*)\s*", message, re.I)
        return match.group(1) if match else None

    @staticmethod
    def _create_prompt(slots: dict) -> str:
        missing = [key for key in ("batch_id", "product", "min_temp_c", "max_temp_c") if key not in slots]
        prompts = {
            "batch_id": "What is the batch ID?",
            "product": "What product name should I record?",
            "min_temp_c": "What minimum demo temperature should I use in °C?",
            "max_temp_c": "What maximum demo temperature should I use in °C?",
        }
        return prompts[missing[0]]

    def _continue_create(self, session_id: str, message: str, slots: dict) -> str:
        slots.update(self._create_slots(message))
        missing = [key for key in ("batch_id", "product", "min_temp_c", "max_temp_c") if key not in slots]
        if missing:
            key = missing[0]
            # A short reply fills the specific slot just requested.
            if key == "batch_id":
                match = re.fullmatch(r"\s*(?:batch(?:\s+id)?\s+|id\s+)?([A-Za-z][A-Za-z0-9_-]{0,39})\s*", message, re.I)
                if match and not re.match(r"create\s+batch\b", message, re.I):
                    slots[key] = match.group(1)
            elif key == "product" and "product" not in slots:
                if (not re.match(r"^\s*create\s+batch\b", message, re.I)
                        and not re.search(r"\b(?:min|max|minimum|maximum)\b", message, re.I)):
                    value = re.sub(r"^\s*product\s+", "", message, flags=re.I).strip(" .,:;\"'")
                    if value:
                        slots[key] = value
            elif key in {"min_temp_c", "max_temp_c"}:
                value = self._temperature_value(message, allow_bare=True)
                if value is not None:
                    slots[key] = value

        missing = [key for key in ("batch_id", "product", "min_temp_c", "max_temp_c") if key not in slots]
        if missing:
            self._set_pending(session_id, "create_batch", slots)
            return self._create_prompt(slots)
        try:
            result = self.create_batch(slots["batch_id"], str(slots["product"]),
                                       float(slots["min_temp_c"]), float(slots["max_temp_c"]))
        except (ValueError, sqlite3.IntegrityError) as error:
            self._clear_pending(session_id)
            return f"Could not create batch: {error} Please start again with a new batch request."
        self._set_active(session_id, result["batch_id"])
        self._clear_pending(session_id)
        return (f"Created batch {result['batch_id']} for {result['product']}. Configured demo range: "
                f"{result['min_temp_c']:g}°C to {result['max_temp_c']:g}°C. This is not a safety standard.")

    def _continue_reading(self, session_id: str, message: str, payload: dict) -> str:
        temperature = payload.get("temperature_c")
        if temperature is None:
            temperature = self._temperature_value(message, allow_bare=True)
        batch_id = payload.get("batch_id") or self._batch_value(message) or self._active_batch(session_id)
        if temperature is None or batch_id is None:
            payload["temperature_c"] = temperature
            payload["batch_id"] = batch_id
            self._set_pending(session_id, "temperature_reading", payload)
            if batch_id is None and temperature is not None:
                return (f"Which batch is the {temperature:g}°C reading for? Provide its ID; "
                        "I will keep the reading in this conversation so you do not need to repeat it.")
            if temperature is None and batch_id is not None:
                return f"What temperature in °C should I record for batch {batch_id}?"
            return "What batch ID and temperature in °C should I record? I will keep each detail you provide."
        try:
            result = self.record_reading(batch_id, float(temperature))
        except (ValueError, LookupError) as error:
            self._clear_pending(session_id)
            return f"I could not record that reading: {error} No reading was saved."
        self._set_active(session_id, result["batch_id"])
        self._clear_pending(session_id)
        return result["message"]

    def respond(self, session_id: str, message: str) -> str:
        msg = message.strip()
        if not msg: return "Please enter a request, or type help."
        low = msg.lower()
        if low in {"hi", "hello", "help"}:
            return ("I can create a batch, record a temperature, show status, record disposition, and simulate release. "
                    "Examples: 'create batch B-01 product dairy min 0 max 10'; 'temperature is 12 C'; "
                    "'show batch B-01'. Incomplete requests prompt for missing details. Demo thresholds are illustrative only.")
        if low in {"cancel", "cancel that", "never mind", "nevermind"}:
            self._clear_pending(session_id)
            return "Cancelled the incomplete request. No new batch or reading was saved."

        pending_intent, pending_payload = self._pending(session_id)
        if pending_intent:
            if pending_intent == "create_batch":
                if low.startswith(("create batch", "temperature", "temp", "show batch", "status of", "record disposition", "release batch")):
                    self._clear_pending(session_id)
                else:
                    return self._continue_create(session_id, msg, pending_payload)
            elif pending_intent == "temperature_reading":
                if low.startswith(("create batch", "show batch", "status of", "record disposition", "release batch")):
                    self._clear_pending(session_id)
                else:
                    return self._continue_reading(session_id, msg, pending_payload)

        if re.match(r"^create\s+batch\b", msg, re.I):
            return self._continue_create(session_id, msg, self._create_slots(msg))

        temperature = self._temperature_value(msg)
        if temperature is not None:
            batch = self._batch_value(msg) or self._active_batch(session_id)
            return self._continue_reading(session_id, msg, {"temperature_c": temperature, "batch_id": batch})
        if re.search(r"\b(?:temperature|temp)(?:\s+reading)?\b", msg, re.I):
            return self._continue_reading(session_id, msg, {"temperature_c": None, "batch_id": self._active_batch(session_id)})

        m = re.search(r"\b(?:show|status\s+of|check)\s+batch\s+([\w-]+)\s*$", msg, re.I)
        if m:
            result = self.batch(m.group(1))
            if not result: return f"Batch {m.group(1).upper()} was not found."
            self._set_active(session_id, result["batch_id"])
            return (f"{result['batch_id']} status: {result['status']}. Product: {result['product']}. "
                    f"Readings: {len(result['readings'])}; incidents: {len(result['incidents'])}; "
                    f"dispositions: {len(result['dispositions'])}.")
        m = re.search(r"record disposition\s+(release|dispose|hold)\s+for\s+(?:batch\s+)?([\w-]+)\s+reviewer\s+(.+?)\s+reason\s+(.+)$", msg, re.I)
        if m:
            try:
                r = self.record_disposition(m.group(2), m.group(1), m.group(3), m.group(4))
                self._set_active(session_id, m.group(2))
                return r["message"]
            except (ValueError, LookupError) as e: return str(e)
        m = re.search(r"release batch\s+([\w-]+)\s+reviewer\s+(.+)$", msg, re.I)
        if m:
            try:
                r = self.release(m.group(1), m.group(2)); return r["message"]
            except (ValueError, LookupError, PermissionError) as e: return str(e)
        return ("I could not match that to a supported request, and no action was taken. Type help for examples, "
                "or rephrase it as a batch creation, temperature reading, batch status, disposition, or release request.")
