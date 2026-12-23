"""Offline safe control simulator and P0 safety interlocks for Dummy_Lab.

This module intentionally performs NO serial I/O and exposes NO real-hardware
transmission path. Real TX remains locked until inverse3_v3 P0 firmware fixes,
J2/J3/J5/J6 reducer polarity correction, J6 reduction verification, and bench
tests are completed.
"""
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from math import isfinite, radians
import numpy as np

from economic import LIMITS, RATIO, INIT, HOME, violations
from controller_pose import controller_fk
from reference_fk import fk, candidate

MODE_READONLY = 'readonly'
MODE_CONTROL = 'control'

# Conservative reference motor-side limits used ONLY for offline duration math.
# These are NOT verified physical motor limits.
SIM_MAX_MOTOR_REV_PER_SEC = 1.5
SIM_MAX_SPEED_PCT = 100.0
SIM_DEFAULT_SPEED_PCT = 30.0
SIM_MAX_IK_JUMP_DEG = 60.0
REAL_TX_LOCKED = True
FIRMWARE_POLARITY_VERIFIED = False


class HardwareTxLockedError(RuntimeError):
    """Raised whenever code attempts to transmit control frames to real hardware."""


def _rot_from_abc(abc_deg):
    rx, ry, rz = (radians(a) for a in abc_deg)
    cx, sx = np.cos(rx), np.sin(rx)
    cy, sy = np.cos(ry), np.sin(ry)
    cz, sz = np.cos(rz), np.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=float)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=float)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=float)
    return Rz @ Ry @ Rx


def _pose_error(current_pose, target_pose):
    dp = np.asarray(target_pose[:3], dtype=float) - np.asarray(current_pose[:3], dtype=float)
    Rc = _rot_from_abc(current_pose[3:])
    Rt = _rot_from_abc(target_pose[3:])
    Re = Rt @ Rc.T
    skew = 0.5 * (Re - Re.T)
    rot_vec = np.array([skew[2, 1], skew[0, 2], skew[1, 0]], dtype=float)
    cos_theta = float(np.clip((np.trace(Re) - 1.0) * 0.5, -1.0, 1.0))
    angle = float(np.arccos(cos_theta))
    if angle > 1e-6 and abs(np.sin(angle)) > 1e-6:
        rot_vec = rot_vec * (angle / np.sin(angle))
    return np.concatenate([dp, rot_vec]), float(np.linalg.norm(dp)), float(np.degrees(angle))


def solve_ik_dls(
    target_pose,
    seed_q,
    max_iter=80,
    damping=1e-2,
    pos_tol=0.5,
    rot_tol_deg=1.0,
    max_joint_jump_deg=SIM_MAX_IK_JUMP_DEG,
):
    """Damped least-squares numerical IK over ideal DH FK (offline only).

    Re-verifies FK accuracy AFTER 2-decimal rounding and guards against large
    single-step configuration jumps (wrist flip near J5 ~ 0 deg singularity).
    Returns (ok, q, pos_err_mm, rot_err_deg, message).
    """
    if len(target_pose) != 6 or len(seed_q) != 6:
        return False, list(seed_q), float('inf'), float('inf'), '需要 6 维位姿和 6 维种子角'
    if not all(isfinite(float(x)) for x in (*target_pose, *seed_q)):
        return False, list(seed_q), float('inf'), float('inf'), '输入含非有限数值'

    seed_arr = np.asarray(seed_q, dtype=float)
    lo = np.array([a for a, _ in LIMITS], dtype=float)
    hi = np.array([b for _, b in LIMITS], dtype=float)
    q = np.clip(seed_arr.copy(), lo, hi)
    eps_deg = 1e-3
    weights = np.array([1.0, 1.0, 1.0, 120.0, 120.0, 120.0], dtype=float)
    best_q = q.copy()
    best_score = float('inf')
    best_errs = (float('inf'), float('inf'))

    for _ in range(max_iter):
        cur = fk(q.tolist(), candidate)
        err, pos_err, rot_err = _pose_error(cur, target_pose)
        score = pos_err + rot_err * 2.0
        if score < best_score:
            best_score = score
            best_q = q.copy()
            best_errs = (pos_err, rot_err)
        if pos_err <= pos_tol and rot_err <= rot_tol_deg:
            q_list = [round(float(x), 2) for x in q]
            if not violations(q_list):
                _, r_pos, r_rot = _pose_error(fk(q_list, candidate), target_pose)
                if r_pos <= pos_tol and r_rot <= rot_tol_deg:
                    if max_joint_jump_deg is not None:
                        jump = max(abs(a - float(b)) for a, b in zip(q_list, seed_arr))
                        if jump > float(max_joint_jump_deg):
                            return (
                                False,
                                q_list,
                                r_pos,
                                r_rot,
                                f'逆解拦截：单步关节跳变 {jump:.1f}° 超过安全上限 {float(max_joint_jump_deg):.0f}°（近奇异翻腕保护）',
                            )
                    return (
                        True,
                        q_list,
                        r_pos,
                        r_rot,
                        f'逆解收敛（位置差 {r_pos:.2f} mm，姿态差 {r_rot:.2f}°）',
                    )

        J = np.zeros((6, 6), dtype=float)
        for j in range(6):
            dq = np.zeros(6, dtype=float)
            dq[j] = eps_deg
            fp = fk((q + dq).tolist(), candidate)
            step_err, _, _ = _pose_error(cur, fp)
            J[:, j] = step_err / eps_deg

        Jw = J * weights[:, None]
        ew = err * weights
        lam = max(damping, 1e-4)
        lhs = Jw.T @ Jw + (lam ** 2) * np.eye(6)
        rhs = Jw.T @ ew
        step = np.linalg.solve(lhs, rhs)
        max_step = float(np.max(np.abs(step)))
        if max_step > 12.0:
            step *= 12.0 / max_step
        q = np.clip(q + step, lo, hi)

    q_list = [round(float(x), 2) for x in best_q]
    _, pos_err, rot_err = _pose_error(fk(q_list, candidate), target_pose)
    return False, q_list, pos_err, rot_err, f'逆解未收敛（最佳位置差 {pos_err:.2f} mm，姿态差 {rot_err:.2f}°）'


@dataclass(frozen=True)
class MovePlan:
    ok: bool
    noop: bool
    target_q: tuple
    duration_s: float
    motor_speeds_rps: tuple
    command: str
    wire_frame: bytes
    reason: str


def build_wire_command(kind, payload=None, speed_pct=None):
    """Build real LF-terminated ASCII wire bytes matching inverse3_v3 ParseCommand."""
    if kind == 'START':
        return b'!START\n'
    if kind == 'DISABLE':
        return b'!DISABLE\n'
    if kind == 'STOP':
        return b'!STOP\n'
    if kind == 'GETJPOS':
        return b'#GETJPOS\n'
    if kind == 'GETLPOS':
        return b'#GETLPOS\n'
    if kind in ('MOVEJ', 'MOVEL'):
        if payload is None or len(payload) != 6:
            raise ValueError(f'{kind} 需要 6 个参数')
        if not all(isfinite(float(x)) for x in payload):
            raise ValueError(f'{kind} 参数含非有限数')
        prefix = '&' if kind == 'MOVEJ' else '@'
        vals = ','.join(f'{float(x):.2f}' for x in payload)
        if speed_pct is not None:
            if not isfinite(float(speed_pct)):
                raise ValueError('速度参数必须为有限数')
            pct = max(1.0, min(SIM_MAX_SPEED_PCT, float(speed_pct)))
            spd = f'{pct:.0f}' if abs(pct - round(pct)) < 1e-6 else f'{pct:.1f}'
            return f'{prefix}{vals},{spd}\n'.encode('ascii')
        return f'{prefix}{vals}\n'.encode('ascii')
    raise ValueError(f'未知命令类型: {kind}')


def format_command(kind, payload=None, speed_pct=None):
    """Escaped single-line command preview string for UI display (never raw TX)."""
    raw = build_wire_command(kind, payload=payload, speed_pct=speed_pct).decode('ascii')
    return raw.replace('\r', '\\r').replace('\n', '\\n')


def plan_move_j(current_q, target_q, speed_pct=SIM_DEFAULT_SPEED_PCT):
    """Safe MoveJ planner preview fixing the P0 inverse3_v3 NaN and J6 ratio bugs.

    Duration is computed from motor-side revolutions (|dq|/360 * RATIO[i]) so J6
    (ratio=1) cannot amplify J1-J5 (ratio=50) speed by 25x. Zero displacement
    returns noop=True with zero finite speeds. Includes the 7th speed field so
    SetJointSpeed is explicitly updated on protocol-compatible firmware.
    """
    if len(current_q) != 6 or len(target_q) != 6:
        return MovePlan(False, False, tuple(current_q), 0.0, (0.0,) * 6, '', b'', '需要六轴关节角')
    if not all(isfinite(float(x)) for x in (*current_q, *target_q)) or not isfinite(float(speed_pct)):
        return MovePlan(False, False, tuple(current_q), 0.0, (0.0,) * 6, '', b'', '拒绝：含 NaN 或 Inf 数值')
    errs = violations(target_q)
    if errs:
        return MovePlan(False, False, tuple(current_q), 0.0, (0.0,) * 6, '', b'', '拒绝越界目标：' + ' · '.join(errs))

    pct = max(1.0, min(SIM_MAX_SPEED_PCT, float(speed_pct)))
    max_rps = SIM_MAX_MOTOR_REV_PER_SEC * (pct / 100.0)
    motor_revs = [abs(float(t) - float(c)) / 360.0 * r for c, t, r in zip(current_q, target_q, RATIO)]
    peak_rev = max(motor_revs)
    wire = build_wire_command('MOVEJ', target_q, speed_pct=pct)
    cmd = wire.decode('ascii').replace('\n', '\\n')

    if peak_rev <= 1e-6:
        return MovePlan(True, True, tuple(float(x) for x in target_q), 0.0, (0.0,) * 6, cmd, wire, '零位移，无需下发（已拦截 0/0 NaN）')

    duration = peak_rev / max_rps
    speeds = tuple(rev / duration for rev in motor_revs)
    if not isfinite(duration) or not all(isfinite(s) for s in speeds):
        return MovePlan(False, False, tuple(current_q), 0.0, (0.0,) * 6, cmd, wire, '拒绝：规划速度非有限数')

    return MovePlan(
        True,
        False,
        tuple(float(x) for x in target_q),
        duration,
        speeds,
        cmd,
        wire,
        f'安全规划通过 · 预计 {duration:.2f} s · 电机峰值 {max(speeds):.3f} rev/s（{pct:.0f}%）',
    )


class ControlSimulator:
    """In-memory safety state machine representing offline dual-mode control."""

    def __init__(self, initial_q=None):
        q = list(HOME if initial_q is None else initial_q)
        self.current_q = q.copy()
        self.target_q = q.copy()
        self.enabled = False
        self.estop = False
        self.speed_pct = SIM_DEFAULT_SPEED_PCT
        self.real_tx_locked = REAL_TX_LOCKED
        self.firmware_polarity_verified = FIRMWARE_POLARITY_VERIFIED
        self.last_command = ''
        self.last_wire = b''
        self.log = deque(maxlen=120)
        self._record('初始化', '离线操控模拟器就绪（默认失能，实机 TX 已锁定）')

    def _record(self, tag, text):
        ts = datetime.now().strftime('%H:%M:%S')
        self.log.append(f'[{ts}] {tag}  {text}')

    def sync_current(self, q):
        self.current_q = [float(x) for x in q]

    def set_speed(self, pct):
        if not isfinite(float(pct)):
            raise ValueError('速度百分比必须为有限数')
        self.speed_pct = max(1.0, min(SIM_MAX_SPEED_PCT, float(pct)))

    def enable(self, current_q):
        """Align target_q to current_q on enable (blocks P0 startup jump bug)."""
        if self.estop:
            self._record('拦截', '急停锁存中，请先点击“解急停”')
            return False, '急停锁存中，无法使能'
        self.sync_current(current_q)
        self.target_q = self.current_q.copy()
        self.enabled = True
        self.last_wire = build_wire_command('START')
        self.last_command = format_command('START')
        msg = f'模拟使能成功 · 目标已对齐当前角 · 预览 {self.last_command}'
        self._record('使能(模拟)', msg)
        return True, msg

    def disable(self):
        self.enabled = False
        self.target_q = self.current_q.copy()
        self.last_wire = build_wire_command('DISABLE')
        self.last_command = format_command('DISABLE')
        msg = f'模拟失能 · 预览 {self.last_command}'
        self._record('失能(模拟)', msg)
        return True, msg

    def emergency_stop(self, current_q=None):
        """Latch E-stop, disarm, align target to current pose (never resends stale target)."""
        if current_q is not None:
            self.sync_current(current_q)
        self.estop = True
        self.enabled = False
        self.target_q = self.current_q.copy()
        self.last_wire = build_wire_command('STOP')
        self.last_command = format_command('STOP')
        msg = f'紧急停止已锁存！已失能并清空旧目标 · 预览 {self.last_command}'
        self._record('E-STOP', msg)
        return True, msg

    def reset_estop(self):
        self.estop = False
        self.enabled = False
        self.target_q = self.current_q.copy()
        self._record('复位', '已解除急停锁存（保持失能，需重新使能）')
        return True, '已解除急停锁存，当前仍处于失能状态'

    def guard_hardware_tx(self):
        """Always refuses real serial control TX until P0 & polarity fixes are verified."""
        if self.real_tx_locked or not self.firmware_polarity_verified:
            raise HardwareTxLockedError(
                '实机操控下发已锁定：板载固件 P0 项未完成核验，且 J2/J3/J5/J6 减速器极性与 J6 减速比待固件修正'
            )

    def prepare_move_j(self, current_q, target_q):
        self.sync_current(current_q)
        if self.estop:
            msg = '急停锁存中，禁止执行 MoveJ'
            self._record('拦截', msg)
            return MovePlan(False, False, tuple(self.current_q), 0.0, (0.0,) * 6, '', b'', msg)
        if not self.enabled:
            msg = '请先点击“使能（模拟）”后再执行 MoveJ'
            self._record('拦截', msg)
            return MovePlan(False, False, tuple(self.current_q), 0.0, (0.0,) * 6, '', b'', msg)
        plan = plan_move_j(self.current_q, target_q, self.speed_pct)
        self.last_command = plan.command
        self.last_wire = plan.wire_frame
        if not plan.ok:
            self._record('拦截', plan.reason)
            return plan
        if plan.noop:
            self._record('忽略', plan.reason)
            return plan
        self.target_q = list(plan.target_q)
        self._record('MoveJ(模拟)', f'{plan.command} · {plan.reason}')
        return plan

    def prepare_move_l(self, current_q, target_pose):
        """Resolve Cartesian target locally via safe IK and emit verified joint MoveJ frame.

        Intentionally avoids firmware @MoveL (which omits currentJoints seed and
        fails to check ikSolves.solFlag in inverse3_v3).
        """
        self.sync_current(current_q)
        if self.estop:
            msg = '急停锁存中，禁止执行 MoveL'
            self._record('拦截', msg)
            return False, None, msg
        if not self.enabled:
            msg = '请先点击“使能（模拟）”后再执行 MoveL'
            self._record('拦截', msg)
            return False, None, msg
        ok, q_sol, pos_err, rot_err, ik_msg = solve_ik_dls(
            target_pose, self.current_q, max_joint_jump_deg=SIM_MAX_IK_JUMP_DEG
        )
        if not ok:
            self._record('逆解拦截', ik_msg)
            return False, None, ik_msg
        plan = plan_move_j(self.current_q, q_sol, self.speed_pct)
        self.last_command = plan.command
        self.last_wire = plan.wire_frame
        if not plan.ok:
            self._record('拦截', plan.reason)
            return False, None, plan.reason
        if not plan.noop:
            self.target_q = list(plan.target_q)
        msg = f'{ik_msg} → 安全关节帧 · {plan.reason}'
        self._record('MoveL→MoveJ(模拟)', f'{self.last_command} · {msg}')
        return True, plan, msg

    def preview_pose(self, q):
        """Return controller-style FK estimate matching inverse3_v3."""
        return controller_fk(q)
