"""Stage-1 controlled bench serial channel for COM4 (unmounted / bench testing).

Safety guardrails enforced in code for Core-STM32F4-fw_inverse3_v3.bin:
- Explicit manual confirmation required before opening COM4.
- Speed hard-capped at BENCH_MAX_SPEED_PCT (20%) and always sent as 7th arg.
- Zero-displacement MoveJ blocked (prevents 0/0 NaN in inverse3_v3 MoveJ).
- Simultaneous J6 (ratio=1) + J1-J5 (ratio=50) MoveJ blocked (prevents 25x J1 speed spike).
- Both Disable and Emergency Stop transmit `!DISABLE\\n` (never relying on `!STOP`,
  which does not broadcast motor disable in inverse3_v3).
- MoveL, calibration, and multi-point auto-sequencing remain locked out in Stage 1.
"""
from math import isfinite
import threading
import time

import monitor
from control_sim import build_wire_command
from economic import LIMITS

BENCH_MAX_SPEED_PCT = 20.0
WRITE_TIMEOUT = 0.50
READ_TIMEOUT = 0.85
BOUNDARY_JITTER_DEG = 1.0


def validate_bench_move_j(current_q, target_q, speed_pct):
    """Validate a Stage-1 single-step MoveJ command before any serial TX.

    Returns (wire_frame_bytes, clamped_speed_pct, summary_text).
    Raises ValueError on any safety rule violation.
    """
    if len(current_q) != 6 or len(target_q) != 6:
        raise ValueError('需要六个关节角')
    if not all(isfinite(float(x)) for x in (*current_q, *target_q)) or not isfinite(float(speed_pct)):
        raise ValueError('拒绝：含 NaN 或 Inf 数值')

    dq = [abs(float(t) - float(c)) for c, t in zip(current_q, target_q)]
    if max(dq) <= 1e-4:
        raise ValueError('零位移已拦截（防止原厂固件 0/0 NaN）')
    if dq[5] > 1e-4 and any(d > 1e-4 for d in dq[:5]):
        raise ValueError('台架安全拦截：禁止 J6（无减速器）与 J1–J5 同时联动，请单独移动 J6')

    send_q = [float(t) for t in target_q]
    for i, (lo, hi) in enumerate(LIMITS):
        val = send_q[i]
        if dq[i] > 1e-4:
            if val < lo or val > hi:
                raise ValueError(f'拒绝越界目标：J{i+1} 目标 {val:.2f}° 超出 {lo}°~{hi}°')
        else:
            if val < lo:
                if lo - val <= BOUNDARY_JITTER_DEG:
                    send_q[i] = float(lo)
                else:
                    raise ValueError(f'J{i+1} 当前 {val:.2f}° 低于下限 {lo}°，请先点 J{i+1} + 回到范围内')
            elif val > hi:
                if val - hi <= BOUNDARY_JITTER_DEG:
                    send_q[i] = float(hi)
                else:
                    raise ValueError(f'J{i+1} 当前 {val:.2f}° 高于上限 {hi}°，请先点 J{i+1} − 回到范围内')

    clamped = max(1.0, min(BENCH_MAX_SPEED_PCT, float(speed_pct)))
    wire = build_wire_command('MOVEJ', send_q, speed_pct=clamped)
    return wire, clamped, f'台架单步 MoveJ（限速 {clamped:.0f}%）'


class BenchSession:
    """Synchronous guarded COM4 control session for Stage-1 bench testing."""

    def __init__(self):
        self._lock = threading.Lock()
        self._dev = None
        self.instance = None
        self.enabled = False
        self.connected = False

    def open(self, settle_s=0.65):
        with self._lock:
            if self.connected:
                raise RuntimeError('实机连接已打开')
            inst = monitor.identity()
            if not inst:
                raise ValueError('当前 COM4 未唯一匹配预期 USB 接口')
            dev = monitor.serial.Serial(
                port=None,
                baudrate=115200,
                timeout=0.04,
                write_timeout=WRITE_TIMEOUT,
            )
            dev.port = monitor.PORT
            dev.dtr = False
            dev.rts = False
            try:
                dev.open()
                if settle_s > 0:
                    time.sleep(settle_s)
                if monitor.identity() != inst:
                    raise ValueError('COM4 实例已变化')
                self._dev = dev
                self.instance = inst
                self.connected = True
                self.enabled = False
                # Verify live link with a read-only joint query first.
                q = self._read_joints_locked()
                return q
            except Exception:
                self.connected = False
                self.enabled = False
                self._dev = None
                try:
                    dev.close()
                except Exception:
                    pass
                raise

    def _read_line_locked(self, deadline):
        dev = self._dev
        raw = bytearray()
        while len(raw) < 160:
            chunk = dev.read(1)
            if chunk:
                raw.extend(chunk)
                if raw.endswith(b'\n'):
                    return bytes(raw)
            if time.monotonic() > deadline:
                raise ValueError('等待主控回包超时')
        raise ValueError('主控回包不完整')

    def _exchange_locked(self, wire_bytes, read_timeout=READ_TIMEOUT):
        if not self.connected or self._dev is None:
            raise RuntimeError('实机未连接')
        dev = self._dev
        reset_in = getattr(dev, 'reset_input_buffer', None)
        if callable(reset_in):
            reset_in()
        else:
            pending = getattr(dev, 'in_waiting', 0)
            if pending:
                dev.read(min(256, pending))
        if dev.write(wire_bytes) != len(wire_bytes):
            raise ValueError('串口写入不完整')
        return self._read_line_locked(time.monotonic() + read_timeout)

    def _read_joints_locked(self, read_timeout=READ_TIMEOUT):
        if not self.connected or self._dev is None:
            raise RuntimeError('实机未连接')
        dev = self._dev
        reset_in = getattr(dev, 'reset_input_buffer', None)
        if callable(reset_in):
            reset_in()
        else:
            pending = getattr(dev, 'in_waiting', 0)
            if pending:
                dev.read(min(256, pending))
        if dev.write(b'#GETJPOS\n') != len(b'#GETJPOS\n'):
            raise ValueError('串口写入不完整')
        deadline = time.monotonic() + read_timeout
        last_err = ValueError('等待主控回包超时')
        for _ in range(6):
            raw = self._read_line_locked(deadline)
            try:
                q = monitor.parse(raw)
            except ValueError as exc:
                # Skip async ack/status lines (e.g. trailing 'ok\r\n' or '15\r\n' from prior MoveJ)
                last_err = exc
                continue
            if max(map(abs, q)) > 3600:
                raise ValueError('关节回读超出解析范围')
            return q
        raise last_err

    def read_joints(self):
        with self._lock:
            return self._read_joints_locked()

    def enable(self):
        with self._lock:
            raw = self._exchange_locked(b'!START\n')
            self.enabled = True
            return raw.decode('ascii', errors='replace').strip()

    def disable(self):
        with self._lock:
            raw = self._exchange_locked(b'!DISABLE\n')
            self.enabled = False
            return raw.decode('ascii', errors='replace').strip()

    def emergency_stop(self):
        """Stage-1 E-stop: always transmit !DISABLE (inverse3_v3 !STOP does not disable)."""
        return self.disable()

    def move_j(self, current_q, target_q, speed_pct):
        wire, clamped, _ = validate_bench_move_j(current_q, target_q, speed_pct)
        with self._lock:
            if not self.enabled:
                raise ValueError('请先点击“使能(实机)”后再发送 MoveJ')
            raw = self._exchange_locked(wire)
            reply = raw.decode('ascii', errors='replace').strip()
            return wire, reply, clamped

    def close(self):
        with self._lock:
            if not self.connected or self._dev is None:
                self.connected = False
                self.enabled = False
                return
            try:
                if self.enabled:
                    try:
                        self._exchange_locked(b'!DISABLE\n', read_timeout=0.35)
                    except Exception:
                        pass
            finally:
                self.enabled = False
                self.connected = False
                try:
                    self._dev.close()
                except Exception:
                    pass
                self._dev = None
