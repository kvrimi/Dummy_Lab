"""Offline dual-mode & safety interlock tests. No serial or hardware access."""
import math
import os
import sys
import time
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from control_sim import (
    MODE_READONLY,
    MODE_CONTROL,
    ControlSimulator,
    HardwareTxLockedError,
    build_wire_command,
    format_command,
    plan_move_j,
    solve_ik_dls,
)
from bench_tx import BenchSession, BENCH_MAX_SPEED_PCT, validate_bench_move_j
from economic import HOME, INIT, RATIO
from reference_fk import fk, candidate


def test_planner_safety():
    # 1. Zero displacement must NOT produce NaN (fixes P0 MoveJ 0/0 bug)
    z = plan_move_j(HOME, HOME, speed_pct=80)
    assert z.ok and z.noop and z.duration_s == 0.0
    assert all(math.isfinite(s) and s == 0.0 for s in z.motor_speeds_rps)

    # 2. Combined J1 + J6 move scales by motor-side revolutions (no 25x J1 amplification)
    p = plan_move_j([0, 0, 90, 0, 0, 0], [1, 0, 90, 0, 0, 2], speed_pct=50)
    assert p.ok and not p.noop
    assert p.motor_speeds_rps[0] > p.motor_speeds_rps[5]
    assert math.isclose(p.motor_speeds_rps[0] / p.motor_speeds_rps[5], (1 * RATIO[0]) / (2 * RATIO[5]), rel_tol=1e-6)
    assert max(p.motor_speeds_rps) <= 1.5 * 0.5 + 1e-9

    # 3. Out-of-limits & NaN rejected
    assert not plan_move_j(HOME, [171, 0, 90, 0, 0, 0]).ok
    assert not plan_move_j(HOME, [float('nan'), 0, 90, 0, 0, 0]).ok
    assert not plan_move_j(HOME, [0, -76, 180, 0, 0, 0]).ok

    # 4. 7-parameter speed field and wire-frame vs escaped UI preview separation
    assert p.wire_frame == b'&1.00,0.00,90.00,0.00,0.00,2.00,50\n'
    assert p.wire_frame.endswith(b'\n') and not p.wire_frame.endswith(b'\\n')
    assert p.command.endswith(',50\\n')
    assert build_wire_command('START') == b'!START\n'
    assert format_command('START') == '!START\\n'


def test_ik_roundtrip():
    seeds = [
        [0, 0, 90, 0, 0, 0],
        [20, -10, 80, 15, -20, 10],
        [-30, 15, 110, -25, 30, -40],
    ]
    for q_true in seeds:
        target = fk(q_true, candidate)
        seed = [x + 2.0 if i < 5 else x - 2.0 for i, x in enumerate(q_true)]
        ok, q_sol, pos_err, rot_err, msg = solve_ik_dls(target, seed)
        assert ok, f'IK failed for {q_true}: {msg}'
        assert pos_err < 0.5 and rot_err < 1.0, (pos_err, rot_err)

    # Unreachable far target rejected
    ok, _, _, _, _ = solve_ik_dls([900, 900, 900, 0, 0, 0], HOME)
    assert not ok

    # Single-step wrist-flip / configuration jump guard
    far_pose = fk([25, 0, 90, 0, 0, 0], candidate)
    ok_jump, _, _, _, msg_jump = solve_ik_dls(far_pose, HOME, max_joint_jump_deg=10.0)
    assert not ok_jump and '跳变' in msg_jump


def test_safety_interlocks():
    sim = ControlSimulator(INIT)
    assert not sim.enabled and not sim.estop and sim.real_tx_locked

    # Hardware TX always hard-locked (both TX lock AND reducer polarity verification lock)
    try:
        sim.guard_hardware_tx()
        raise AssertionError('expected HardwareTxLockedError')
    except HardwareTxLockedError:
        pass
    sim.real_tx_locked = False
    try:
        sim.guard_hardware_tx()
        raise AssertionError('expected polarity lock HardwareTxLockedError')
    except HardwareTxLockedError:
        pass
    sim.real_tx_locked = True

    # Cannot move while disabled
    assert not sim.prepare_move_j(INIT, HOME).ok

    # Enable aligns target_q to current pose (prevents P0 startup jump)
    custom = [10.0, -20.0, 100.0, 5.0, -10.0, 15.0]
    ok, _ = sim.enable(custom)
    assert ok and sim.enabled and sim.target_q == custom

    # Safe MoveJ allowed when enabled
    plan = sim.prepare_move_j(custom, HOME)
    assert plan.ok and not plan.noop and sim.target_q == HOME

    # E-stop latches, disarms, aligns target to current pose (never resends stale target)
    mid = [5.0, -10.0, 95.0, 2.0, -5.0, 7.0]
    sim.emergency_stop(mid)
    assert sim.estop and not sim.enabled and sim.target_q == mid
    assert not sim.enable(mid)[0]
    assert not sim.prepare_move_j(mid, HOME).ok
    assert not sim.prepare_move_l(mid, fk(HOME, candidate))[0]

    # Explicit reset clears E-stop latch but keeps disarmed
    sim.reset_estop()
    assert not sim.estop and not sim.enabled
    assert not sim.prepare_move_j(mid, HOME).ok

    # Stage-1 bench MoveJ safety validator: blocks 0-displacement, blocks J6 mixed move, clamps speed <= 20%
    try:
        validate_bench_move_j(HOME, HOME, 15)
        raise AssertionError('expected zero-displacement block')
    except ValueError as exc:
        assert '零位移' in str(exc)
    try:
        validate_bench_move_j(HOME, [10, 0, 90, 0, 0, 15], 15)
        raise AssertionError('expected J6 mixed-axis block')
    except ValueError as exc:
        assert 'J6' in str(exc)
    wire_j1, spd_j1, _ = validate_bench_move_j(HOME, [10, 0, 90, 0, 0, 0], 80)
    assert spd_j1 == BENCH_MAX_SPEED_PCT and wire_j1 == b'&10.00,0.00,90.00,0.00,0.00,0.00,20\n'
    wire_j6, spd_j6, _ = validate_bench_move_j(HOME, [0, 0, 90, 0, 0, 30], 12)
    assert spd_j6 == 12.0 and wire_j6 == b'&0.00,0.00,90.00,0.00,0.00,30.00,12\n'


def check_panel_readability(stack):
    from PySide6.QtWidgets import QLabel, QDoubleSpinBox, QPushButton

    def luminance(color):
        def linear(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = map(linear, color.getRgbF()[:3])
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    # Transparent axis labels sit on the stack, not on their own palette background.
    image = stack.grab().toImage()
    background = image.pixelColor(4, image.height() // 2)
    page = stack.currentWidget()
    fields = page.findChildren(QDoubleSpinBox)
    assert len(fields) == 6
    for widget in page.findChildren(QLabel) + fields + page.findChildren(QPushButton):
        if not widget.isVisible():
            continue
        assert widget.height() >= widget.minimumSizeHint().height(), widget.text()
        if isinstance(widget, QLabel):
            assert widget.width() >= widget.minimumSizeHint().width(), widget.text()
        palette = widget.palette()
        fg = palette.color(widget.foregroundRole())
        bg = background if isinstance(widget, QLabel) else palette.color(widget.backgroundRole())
        low, high = sorted((luminance(fg), luminance(bg)))
        ratio = (high + 0.05) / (low + 0.05)
        assert ratio >= 4.5, (widget.text(), fg.name(), bg.name(), ratio)


def check_readonly(w):
    assert w.mode == MODE_READONLY and not w.editable()
    assert not w.lab.isEnabled() and not w.points.isEnabled()
    assert not w.nav.isTabEnabled(1) and not w.nav.isTabEnabled(2)
    assert w.nav.isTabEnabled(0) and w.nav.isTabEnabled(3)
    assert not any(widget.isEnabled() for widget in w.offlineControls)
    assert not w.sim_enable() and not w.sim.enabled
    assert not w.execute_points_sim([(0, HOME)]) and w.mode == MODE_READONLY
    pose, frames = w.view.q.copy(), w.frames.copy()
    for slider, spin in w.ctrl:
        assert not slider.isEnabled() and not spin.isEnabled() and spin.isReadOnly()
        before = spin.value()
        spin.setValue(before + 1)
        assert spin.value() == before
    for key in ('kp', 'vp'):
        field = w.lab.fields[key]
        before = w.lab.profiles[0][key]
        assert not field.isEnabled()
        field.setValue(before + 1)
        assert w.lab.profiles[0][key] == field.value() == before
    w.points.store()
    assert not any(w.points.data)
    w.resting()
    w.clear()
    w.start()
    w.scrub(5000)
    assert not w.playTimer.isActive() and w.view.q == pose and w.frames == frames


def test_qt_dual_mode():
    try:
        import main
        import monitor
        from PySide6.QtTest import QTest
    except ModuleNotFoundError:
        print('SKIP Qt UI checks (PySide6 not installed in this Python)')
        return

    def forbidden(*args, **kwargs):
        raise AssertionError('unexpected device access')

    monitor.serial.Serial = monitor.identity = forbidden
    a = main.app()
    w = main.Studio()
    w.resize(1060, 700)
    w.show()
    a.processEvents()
    try:
        assert w.mode == MODE_READONLY
        assert not w.safetyDeck.isVisible()
        assert w.minimumSizeHint().width() <= 1060 and w.minimumSizeHint().height() <= 700
        check_panel_readability(w.deckStack)
        check_readonly(w)
        for idx in (1, 2):
            w.tabs.setCurrentIndex(idx)
            assert w.tabs.currentIndex() == w.nav.currentIndex() == 0
        w.nav.setCurrentIndex(3)
        assert not w.diag.snapshot and not w.save.isEnabled()
        w.nav.setCurrentIndex(0)

        # Switch to control mode
        w.set_mode(MODE_CONTROL)
        a.processEvents()
        assert w.mode == MODE_CONTROL and w.safetyDeck.isVisible()
        assert w.lab.isEnabled() and w.points.isEnabled() and w.editable()
        w.lab.fields['kp'].setValue(101)
        w.begin(monitor.Monitor())
        assert w.worker is None
        assert not w.connectBtn.isEnabled()
        assert not w.execJBtn.isEnabled() and not w.execLBtn.isEnabled()
        # A wrapped preview leaves the least room for the six rows at 1060 x 700.
        preview = main.format_command('MOVEL', [-499.99, -499.99, -100, -180, -90, -180])
        w.cmdPreview.setText(f'[离线模拟 · 预览] {preview}')
        for idx in (1, 0):
            w.set_ctrl_submode(idx)
            a.processEvents()
            assert w.deckStack.currentIndex() == idx
            check_panel_readability(w.deckStack)

        # Enable -> execute MoveJ -> E-stop interrupts AND locks out all replay/preset paths
        assert w.sim_enable()
        assert w.execJBtn.isEnabled() and w.execLBtn.isEnabled()
        w.ctrl[0][1].setValue(25.0)
        a.processEvents()
        check_panel_readability(w.deckStack)
        w.sim_exec_j()
        assert w.simAnim is not None
        QTest.qWait(80)
        w.sim_estop()
        stopped_q = w.view.q.copy()
        assert w.sim.estop and not w.sim.enabled and w.simAnim is None
        w.home(); w.resting(); w.start(); w.edit(0, 0.0)
        assert not w.playTimer.isActive() and w.view.q == stopped_q
        w.sim_reset_estop()
        assert not w.sim.estop and not w.sim.enabled
        w.home()

        # Re-enable -> verify unexecuted slider draft does NOT corrupt MoveL or execute_points_sim start pose
        assert w.sim_enable()
        assert w.sim.current_q == HOME
        w.ctrl[0][1].setValue(40.0)  # unexecuted draft
        assert w.view.q[0] == 40.0 and w.sim.current_q == HOME
        assert w.execute_points_sim([(2.0, [15.0, 0.0, 90.0, 0.0, 0.0, 0.0])])
        assert w.simAnim is not None and w.simAnim['start'] == HOME
        w.stop_sim_anim()
        w.sim.sync_current(HOME); w.display(HOME, '操控模拟')
        w.ctrl[0][1].setValue(35.0)  # unexecuted draft before switching to MoveL
        w.set_ctrl_submode(1)
        a.processEvents()
        assert w.view.q == HOME
        check_panel_readability(w.deckStack)
        w.cart_jog(0, 1)  # +5 mm in X
        w.sim_exec_l()
        assert w.simAnim is not None
        assert w.sim.last_wire.startswith(b'&') and w.sim.last_wire.endswith(b',30\n')
        w.tabs.setCurrentWidget(w.lab)

        # Back to readonly mode (auto-disarms sim)
        w.set_mode(MODE_READONLY)
        a.processEvents()
        assert w.mode == MODE_READONLY and not w.safetyDeck.isVisible()
        assert not w.sim.enabled
        assert w.connectBtn.isEnabled()
        assert w.tabs.currentIndex() == 0 and w.simAnim is None
        assert w.view.q == HOME and w.source == '示意姿态'
        check_readonly(w)
        w.set_mode(MODE_CONTROL)
        assert w.lab.fields['kp'].value() == 101
        w.tabs.setCurrentWidget(w.points)
        w.set_mode(MODE_READONLY)
        assert w.tabs.currentIndex() == 0

        # Mutual exclusion: cannot switch to control mode while Monitor active
        with patch.object(monitor, 'identity', return_value='MOCK'):
            class FakeDev:
                in_waiting = 0
                def __init__(self, **kw): pass
                def __enter__(self): return self
                def __exit__(self, *args): pass
                def open(self): pass
                def write(self, v):
                    vals = main.observed if v == b'#GETLPOS\n' else main.historic
                    self.buf = ('ok ' + ' '.join(f'{x:.2f}' for x in vals) + '\r\n').encode()
                    return len(v)
                def read(self, n):
                    d, self.buf = self.buf[:n], self.buf[n:]
                    return d
            with patch.object(monitor.serial, 'Serial', FakeDev):
                w.begin(monitor.Monitor())
                deadline = time.monotonic() + 5
                while not w.last and time.monotonic() < deadline:
                    QTest.qWait(20)
                w.set_mode(MODE_CONTROL)
                assert w.mode == MODE_READONLY
                assert w.last and w.save.isEnabled()
                check_readonly(w)
                w.stop()
                assert w.worker.wait(2500)
                a.processEvents()
                assert w.worker is None and w.view.frozen
                check_readonly(w)

        # Stage-1 controlled bench mock-serial end-to-end verification
        w.set_mode(MODE_CONTROL)
        a.processEvents()
        sent = []
        bench_q = [0.00, -75.15, 180.12, 0.00, 0.00, 0.00]
        class FakeBenchDev:
            in_waiting = 0
            def __init__(self, **kw):
                assert kw['port'] is None and kw['baudrate'] == 115200
                self.buf = b''
                self.closed = False
            def open(self):
                assert self.port == 'COM4' and not self.dtr and not self.rts
            def write(self, v):
                sent.append(v)
                if v == b'#GETJPOS\n':
                    # Simulate stray async 'ok\r\n' left by prior MoveJ right before real joint frame
                    self.buf = b'ok\r\nok ' + ' '.join(f'{x:.2f}' for x in bench_q).encode() + b'\r\n'
                elif v == b'!START\n':
                    self.buf = b'Started ok\r\n'
                elif v == b'!DISABLE\n':
                    self.buf = b'Disabled ok\r\n'
                elif v.startswith(b'&'):
                    parts = [float(x) for x in v[1:].decode().strip().split(',')]
                    bench_q[:] = parts[:6]
                    self.buf = b'15\r\nok\r\n'
                else:
                    self.buf = b'ok\r\n'
                return len(v)
            def read(self, n):
                d, self.buf = self.buf[:n], self.buf[n:]
                return d
            def close(self):
                self.closed = True

        with patch.object(monitor, 'identity', return_value='USB\\VID_1209&PID_0D32&MI_00\\MOCK'):
            with patch.object(monitor.serial, 'Serial', FakeBenchDev):
                assert w.connect_bench(BenchSession(), settle_s=0)
                a.processEvents()
                assert w.bench is not None and w.speedSlider.maximum() == int(BENCH_MAX_SPEED_PCT)
                assert w.speedSlider.value() == 10
                # Live bench UI is simplified to jog-only controls (no sliders, MoveL, presets, or track card)
                assert not w.subJBtn.isVisible() and not w.subLBtn.isVisible() and not w.execJBtn.isVisible()
                assert not w.homeBtn.isVisible() and not w.rest.isVisible() and not w.trackCard.isVisible()
                for s, b in w.ctrl:
                    assert not s.isVisible() and b.isReadOnly()
                assert w.sim_enable()
                assert b'!START\n' in sent
                # Live bench 3D model uses unified assembled AXIS_SIGN=(1,1,-1,1,-1,-1) matching real hardware
                import viewport, numpy as np
                w.display([10.0, -60.0, 170.0, 0.0, 0.0, 0.0], '实机操控')
                assert np.allclose(w.view.model_frames(), viewport.chain([10.0, -60.0, 170.0, 0.0, 0.0, 0.0], apply_sign=True))
                # Click-once and zero-backlog hold-to-repeat jogging (instant stop on release)
                w.jogStepBox.setCurrentText('2°')
                w.jog_press(0, 1)  # immediate +2° step on J1; jogTimer MUST start for hold-to-repeat
                assert w.jogTimer.isActive() and '[实机拦截]' not in w.cmdPreview.text()
                assert b'&2.00,-75.00,180.00,0.00,0.00,0.00,10\n' in sent
                # While motor is still mid-flight (0.50° vs target 2.00°), _jog_repeat MUST NOT queue another MoveJ
                bench_q[0] = 0.50
                tx_before = len(sent)
                w._jog_repeat()
                assert w.view.q[0] == 0.50 and not any(m.startswith(b'&') for m in sent[tx_before:])
                # Once motor nears target (1.70° within 0.45° of 2.00°), _jog_repeat sends a small 1.0° hold step
                bench_q[0] = 1.70
                w._jog_repeat()
                assert b'&2.70,-75.00,180.00,0.00,0.00,0.00,10\n' in sent
                w.jog_release()
                assert not w.jogTimer.isActive()
                # Continuous readback tracks to 2.70°, settles to [实机到位] and drops to 600 ms heartbeat
                w.bench_sync_readback()
                assert w.view.q[0] == 2.70 and w.sim.current_q[0] == 2.70
                w.bench_sync_readback()
                assert '[实机到位]' in w.cmdPreview.text() and w.benchSyncTimer.interval() == 600
                # Inverted assembled axes (J3/J5/J6) flip jog command sign to match physical + 3D direction
                bench_q[:] = [2.70, -75.0, 120.0, 0.0, 0.0, 0.0]
                w.jog_press(4, 1); w.jog_release()  # J5 + -> controller -2.00° (real & 3D both +2°)
                assert b'&2.70,-75.00,120.00,0.00,-2.00,0.00,10\n' in sent
                w.jog_press(5, 1); w.jog_release()  # J6 + -> controller -2.00° (real & 3D both +2°)
                assert b'&2.70,-75.00,120.00,0.00,-2.00,-2.00,10\n' in sent
                w.jog_press(2, -1); w.jog_release()  # J3 - -> controller +2.00° (122.00°, real & 3D both unfold)
                assert b'&2.70,-75.00,122.00,0.00,-2.00,-2.00,10\n' in sent
                # When J3 is already at firmware upper limit 180°, J3 - surfaces clear firmware-polarity note
                bench_q[:] = [2.70, -75.0, 180.0, 0.0, 0.0, 0.0]
                w.jog_press(2, -1); w.jog_release()
                assert '固件上限 180°' in w.cmdPreview.text()
                # Far out-of-range unmoved axis surfaces clear guidance in cmdPreview and recovers via J2 +
                bench_q[:] = [4.0, -78.31, 180.0, 0.0, 0.0, 0.0]
                w.jog_press(0, 1)
                assert '[实机拦截]' in w.cmdPreview.text() and 'J2' in w.cmdPreview.text()
                w.jog_press(1, 1)
                w.jog_release()
                w.bench_sync_readback()
                assert w.sim.current_q[1] == -75.0
                # Stage-1 E-stop MUST transmit !DISABLE (never !STOP)
                assert w.sim_estop()
                assert sent[-1] == b'!DISABLE\n' and b'!STOP\n' not in sent
                w.disconnect_bench()
                a.processEvents()
                assert w.bench is None and w.speedSlider.maximum() == 100
                assert w.subJBtn.isVisible() and w.subLBtn.isVisible() and w.execJBtn.isVisible()
                assert w.homeBtn.isVisible() and w.rest.isVisible() and w.trackCard.isVisible()
                for s, b in w.ctrl:
                    assert s.isVisible() and not b.isReadOnly()
    finally:
        w.close()


if __name__ == '__main__':
    test_planner_safety()
    test_ik_roundtrip()
    test_safety_interlocks()
    test_qt_dual_mode()
    print('PASS dual-mode planner, IK, safety interlocks, hardware TX lock')
