"""Kinova Gen3 lite teleop protocol. Mirrors so101/transport.py structure."""

import json
import socket
import threading
import time
from collections import deque

JOINT_KEYS = ("joint_1", "joint_2", "joint_3", "joint_4", "joint_5", "joint_6")
PROTOCOL = "alloy-kinova-v1"
COMMANDS = {"stop", "preview"}
MAX_LINE = 4096


def joint_values(row: dict) -> dict[str, float]:
    return {k: float(row[k]) for k in JOINT_KEYS}


class KinovaServer:
    """One TCP server per arm. Same handshake/seq/stale pattern as so101/transport.py."""

    def __init__(self, robot_id: str, port: int, host: str = "0.0.0.0"):
        self.robot_id = robot_id
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.port = self.sock.getsockname()[1]
        self.sock.listen(1)
        self.sock.settimeout(0.2)
        self.lock = threading.Lock()
        self.latest: dict | None = None
        self.received_at: float = 0.0
        self.commands: deque = deque(maxlen=16)
        self.frames: int = 0
        self.connections: int = 0
        self.rejected: int = 0
        self.source: str | None = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._thread.join(timeout=2)
        self.sock.close()

    def snapshot(self) -> tuple:
        with self.lock:
            cmds = list(self.commands)
            self.commands.clear()
            return self.latest, self.received_at, cmds, self.source, self.connections

    def _serve(self):
        while not self._stop.is_set():
            try:
                conn, _ = self.sock.accept()
            except TimeoutError:
                continue
            with conn:
                conn.settimeout(0.2)
                with self.lock:
                    self.connections += 1
                    self.latest = None
                    self.source = None
                    self.commands.clear()
                try:
                    self._connection(conn)
                except (OSError, ValueError, KeyError, TypeError):
                    with self.lock:
                        self.rejected += 1
                finally:
                    with self.lock:
                        self.latest = None
                        self.source = None

    def _connection(self, conn: socket.socket):
        buf = b""
        ready = False
        last_seq = -1
        while not self._stop.is_set():
            try:
                chunk = conn.recv(4096)
            except TimeoutError:
                continue
            if not chunk:
                return
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if len(line) > MAX_LINE:
                    raise ValueError("oversized frame")
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise TypeError("expected object")
                if not ready:
                    if (
                        row.get("protocol") != PROTOCOL
                        or row.get("robot_id") != self.robot_id
                        or row.get("source") not in {"simulated", "physical"}
                    ):
                        raise ValueError(f"invalid handshake for {self.robot_id}")
                    with self.lock:
                        self.source = row["source"]
                    ready = True
                    conn.sendall(b'{"ack":true}\n')
                elif "cmd" in row:
                    if row["cmd"] not in COMMANDS:
                        raise ValueError("unknown command")
                    with self.lock:
                        self.commands.append(row)
                else:
                    seq = row.get("seq")
                    if type(seq) is not int or seq <= last_seq:
                        raise ValueError("sequence must increase")
                    values = joint_values(row)
                    last_seq = seq
                    with self.lock:
                        self.latest = values
                        self.received_at = time.monotonic()
                        self.frames += 1
