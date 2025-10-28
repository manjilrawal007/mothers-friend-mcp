"""Tool implementations and JSON schemas for MCP.

Each tool follows the OpenAI "function calling" style where a tool is
described with a name, description and a JSON Schema for its parameters.

Tools implemented:
- send_alert(mother_id, message)
- schedule_visit(mother_id, chw_id)
- get_chw_for_area(area)
- get_mother_status(mother_id)

Tools support a `mode` flag ("mock" or "real"); in real mode the
`send_alert` will call Twilio via the existing `twilio_service` helpers.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Tuple

from ..twilio_service import send_sms, TwilioConfigError


ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data"
VISITS_LOG = DATA_DIR / "visits.csv"
REASONING_LOG = DATA_DIR / "reasoning_log.json"


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", newline="") as fh:
        reader = csv.DictReader(fh)
        return list(reader)


def _append_visit_record(mother_id: str, chw_id: str) -> dict:
    # ensure visits file exists and append a record
    exists = VISITS_LOG.exists()
    with VISITS_LOG.open("a", newline="") as fh:
        fieldnames = ["timestamp", "mother_id", "chw_id"]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        if not exists:
            writer.writeheader()
        rec = {"timestamp": datetime.utcnow().isoformat(), "mother_id": mother_id, "chw_id": chw_id}
        writer.writerow(rec)
    return rec


def _find_chw_for_area(area: str) -> dict | None:
    chws = _read_csv(DATA_DIR / "chws.csv")
    # very simple heuristic: return first CHW; could be improved
    return chws[0] if chws else None


def _get_mother(mother_id: str) -> dict | None:
    mothers = _read_csv(DATA_DIR / "mothers.csv")
    for m in mothers:
        if m.get("id") == mother_id:
            return m
    return None


def send_alert_tool(mother_id: str, message: str, mode: str = "mock") -> dict:
    """Send SMS alert to mother. In mock mode returns a fake SID."""
    mother = _get_mother(mother_id)
    if not mother:
        return {"ok": False, "error": f"mother {mother_id} not found"}

    to = mother.get("phone")
    body = message
    if mode == "mock":
        # fake sid
        sid = f"MOCK-SID-{mother_id}-{int(datetime.utcnow().timestamp())}"
        return {"ok": True, "sid": sid, "to": to, "body": body}

    # real mode, call twilio helper
    try:
        sid = send_sms(to=to, body=body)
    except TwilioConfigError as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

    return {"ok": True, "sid": sid, "to": to, "body": body}


def schedule_visit_tool(mother_id: str, chw_id: str) -> dict:
    # append to visits.csv
    mother = _get_mother(mother_id)
    if not mother:
        return {"ok": False, "error": f"mother {mother_id} not found"}
    rec = _append_visit_record(mother_id, chw_id)
    return {"ok": True, "visit": rec}


def get_chw_for_area_tool(area: str) -> dict:
    chw = _find_chw_for_area(area)
    if not chw:
        return {"ok": False, "error": "no CHW available"}
    return {"ok": True, "chw": chw}


def get_mother_status_tool(mother_id: str) -> dict:
    mother = _get_mother(mother_id)
    if not mother:
        return {"ok": False, "error": f"mother {mother_id} not found"}
    return {"ok": True, "mother": mother}


TOOL_DEFINITIONS: dict[str, dict[str, Any]] = {
    "send_alert": {
        "fn": send_alert_tool,
        "schema": {
            "name": "send_alert",
            "description": "Send an SMS alert to a mother by id",
            "parameters": {
                "type": "object",
                "properties": {
                    "mother_id": {"type": "string"},
                    "message": {"type": "string"},
                    "mode": {"type": "string", "enum": ["mock", "real"]},
                },
                "required": ["mother_id", "message"],
            },
        },
    },
    "schedule_visit": {
        "fn": schedule_visit_tool,
        "schema": {
            "name": "schedule_visit",
            "description": "Schedule a CHW visit for a mother",
            "parameters": {
                "type": "object",
                "properties": {
                    "mother_id": {"type": "string"},
                    "chw_id": {"type": "string"},
                },
                "required": ["mother_id", "chw_id"],
            },
        },
    },
    "get_chw_for_area": {
        "fn": get_chw_for_area_tool,
        "schema": {
            "name": "get_chw_for_area",
            "description": "Return nearest community health worker for an area",
            "parameters": {
                "type": "object",
                "properties": {"area": {"type": "string"}},
                "required": ["area"],
            },
        },
    },
    "get_mother_status": {
        "fn": get_mother_status_tool,
        "schema": {
            "name": "get_mother_status",
            "description": "Return the registry record for a mother",
            "parameters": {
                "type": "object",
                "properties": {"mother_id": {"type": "string"}},
                "required": ["mother_id"],
            },
        },
    },
}


def get_tool_schema_list() -> list[dict]:
    return [v["schema"] for v in TOOL_DEFINITIONS.values()]


def call_tool(name: str, arguments: dict) -> dict:
    info = TOOL_DEFINITIONS.get(name)
    if not info:
        return {"ok": False, "error": f"unknown tool {name}"}
    fn = info["fn"]
    # allow extra arbitrary arguments; fn should ignore unexpected keys
    return fn(**arguments)
