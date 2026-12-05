"""MCAP logger for arbiter decisions and joint telemetry.

Format: JSON-encoded messages on two topics:
  /arbiter/decision  - one per operator request
  /kinova/joints     - joint telemetry snapshot at decision time

Verify MCAP loads before first use: call verify_roundtrip().
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

try:
    from mcap.writer import Writer
    from mcap.reader import make_reader
    _MCAP_OK = True
except ImportError:
    _MCAP_OK = False


DECISION_SCHEMA = json.dumps({
    "type": "object",
    "properties": {
        "ts": {"type": "number"},
        "target": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3},
        "winner": {"type": ["string", "null"]},
        "reason": {"type": "string"},
        "candidates": {"type": "array", "items": {"type": "string"}},
    },
}).encode()

JOINTS_SCHEMA = json.dumps({
    "type": "object",
    "properties": {
        "ts": {"type": "number"},
        "robot_id": {"type": "string"},
        "joints": {"type": "object"},
        "source": {"type": "string"},
    },
}).encode()


class McapLogger:
    def __init__(self, path: str | Path):
        if not _MCAP_OK:
            raise ImportError("mcap package not installed; run: uv add mcap")
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(self._path, "wb")
        self._writer = Writer(self._fh)
        self._writer.start(profile="", library="alloy-hackathon")
        self._dec_schema = self._writer.register_schema(
            name="arbiter.Decision", encoding="jsonschema", data=DECISION_SCHEMA
        )
        self._jnt_schema = self._writer.register_schema(
            name="kinova.Joints", encoding="jsonschema", data=JOINTS_SCHEMA
        )
        self._dec_ch = self._writer.register_channel(
            topic="/arbiter/decision", message_encoding="json", schema_id=self._dec_schema
        )
        self._jnt_ch = self._writer.register_channel(
            topic="/kinova/joints", message_encoding="json", schema_id=self._jnt_schema
        )
        self._seq = 0

    def _now_ns(self) -> int:
        return int(time.time() * 1e9)

    def log_decision(self, target: tuple, winner: str | None, reason: str, candidates: list) -> None:
        ts_ns = self._now_ns()
        msg = json.dumps({"ts": ts_ns / 1e9, "target": list(target),
                          "winner": winner, "reason": reason, "candidates": candidates}).encode()
        self._writer.add_message(self._dec_ch, log_time=ts_ns, data=msg,
                                 publish_time=ts_ns, sequence=self._seq)
        self._seq += 1

    def log_joints(self, robot_id: str, joints: dict[str, float], source: str = "simulated") -> None:
        ts_ns = self._now_ns()
        msg = json.dumps({"ts": ts_ns / 1e9, "robot_id": robot_id,
                          "joints": joints, "source": source}).encode()
        self._writer.add_message(self._jnt_ch, log_time=ts_ns, data=msg,
                                 publish_time=ts_ns, sequence=self._seq)
        self._seq += 1

    def close(self) -> Path:
        self._writer.finish()
        self._fh.close()
        return self._path

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def verify_roundtrip(tmp_path: str | Path = "/tmp/mcap_verify.mcap") -> bool:
    """Write one message and read it back. Returns True if MCAP JSON encoding works."""
    if not _MCAP_OK:
        print("MCAP NOT AVAILABLE: install with 'uv add mcap'")
        return False
    path = Path(tmp_path)
    with McapLogger(path) as log:
        log.log_decision((0.3, 0.0, 0.5), "arm_a", "test", ["arm_a"])
    with open(path, "rb") as f:
        reader = make_reader(f)
        msgs = list(reader.iter_messages(topics=["/arbiter/decision"]))
    assert len(msgs) == 1
    _schema, _channel, message = msgs[0]
    data = json.loads(message.data)
    assert data["winner"] == "arm_a"
    print(f"MCAP roundtrip OK: {path}")
    return True


if __name__ == "__main__":
    verify_roundtrip()
