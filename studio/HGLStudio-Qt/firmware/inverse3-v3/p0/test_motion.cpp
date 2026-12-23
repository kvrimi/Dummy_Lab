#include "protocol.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <string>

#ifdef NDEBUG
#error Assertions must be enabled
#endif

using namespace p0;

struct Recorder {
    Axes aligned{};
    Plan sent{};
    int enables = 0, moves = 0, disables = 0;
    bool enableOK = true, sendOK = true, disableOK = true;
    bool alignAndEnable(const Axes& a) { ++enables; aligned = a; return enableOK; }
    bool submit(const Plan& p) { ++moves; sent = p; return sendOK; }
    bool disable() { ++disables; return disableOK; }
};

Limits synthetic() {
    Limits limits;
    limits.speed.fill(10);
    limits.acceleration.fill(1000);
    return limits;
}

struct Fixture {
    Recorder bus;
    Controller<Recorder> ctrl{bus, synthetic()};
    bool axis(unsigned i, float turns, uint32_t now, uint8_t done = 1) {
        uint8_t bytes[8]{};
        std::memcpy(bytes, &turns, sizeof turns);
        bytes[4] = done;
        return ctrl.receive(((i+1)<<7) | 0x23, true, bytes, sizeof bytes, now);
    }
    void sample(uint32_t now, const Axes& angles = initial) {
        for (unsigned i = 0; i < 6; ++i)
            assert(axis(i, (angles[i]-initial[i])*direction[i]*ratio[i]/360, now));
    }
    void start(uint32_t now = 0) {
        sample(now);
        assert(ctrl.enable(now) == Result::Aligned);
    }
};

constexpr Axes one{1,-75,180,0,0,0}, mixed{1,-75,180,0,0,2};

void feedbackTests() {
    Fixture f;
    uint8_t bytes[8]{};
    for (unsigned i = 0; i < 5; ++i) assert(f.axis(i, 0, 1));
    for (unsigned id : {0x23, 0x3a3, 0x325})
        assert(!f.ctrl.receive(id, true, bytes, 8, 1));
    assert(!f.ctrl.receive(0x323, false, bytes, 8, 1));
    assert(!f.ctrl.receive(0x323, true, nullptr, 8, 1));
    assert(!f.ctrl.receive(0x323, true, bytes, 9, 1));
    assert(!f.axis(5, INFINITY, 1));
    assert(!f.axis(5, NAN, 1));
    assert(!f.axis(5, 3, 1));
    assert(!f.axis(5, 0, 1, 2));
    assert(f.ctrl.enable(1) == Result::MissingFeedback);
    assert(f.axis(5, 0, 2, 0));
    assert(f.ctrl.enable(2) == Result::MissingFeedback);
    assert(f.axis(5, 0, 17));
    assert(f.ctrl.enable(17) == Result::MissingFeedback); // skew
    f.sample(18);
    assert(f.ctrl.enable(69) == Result::MissingFeedback);
    const Axes q{12,-60,150,30,45,-40};
    f.sample(70, q);
    assert(f.ctrl.enable(70) == Result::Aligned);
    for (unsigned i = 0; i < 6; ++i) assert(std::fabs(q[i]-f.bus.aligned[i]) < .0001f);
    assert(f.ctrl.tick(71) == Result::Aligned && f.bus.enables == 1 && !f.bus.moves);
    assert(!f.axis(1, NAN, 72));
    f.sample(73);
    assert(f.ctrl.tick(73) == Result::Fault && f.bus.disables == 1);
    Fixture gap;
    gap.start();
    gap.sample(51);
    assert(gap.ctrl.tick(51) == Result::Fault);
    Fixture wrap;
    wrap.start(UINT32_MAX-10);
    assert(wrap.ctrl.tick(3) == Result::Aligned);
    assert(wrap.ctrl.tick(40) == Result::Fault);
    Fixture bad;
    bad.bus.enableOK = false;
    bad.sample(0);
    assert(bad.ctrl.enable(0) == Result::Fault && bad.bus.disables == 1);
    Controller<Recorder> locked(bad.bus, Limits{});
    assert(locked.enable(0) == Result::Locked && bad.bus.enables == 1);
    std::puts("PASS fresh six-axis feedback, current J1=12 aligned to 12, no startup move");
}

void plannerTests() {
    auto limits = synthetic();
    Plan p;
    assert(plan(initial, one, 80, limits, p) == Result::Planned);
    const float single = p.peak[0];
    assert(plan(initial, mixed, 80, limits, p) == Result::Planned);
    assert(single == p.peak[0] && std::fabs(single-8) < .0001f);
    assert(std::fabs(p.peak[5]-.32f) < .0001f);
    std::printf("Synthetic motor rev/s: J1 alone %.3f, mixed J1 %.3f J6 %.3f\n",
                single, p.peak[0], p.peak[5]);
    assert(plan(initial, initial, 80, limits, p) == Result::NoMove);
    assert(p.seconds == 0 && p.peak == Axes{});
    for (float x : {NAN, INFINITY, -1.f, 0.f, 101.f})
        assert(plan(initial, one, x, limits, p) == Result::Invalid);
    for (unsigned i = 0; i < 6; ++i) {
        for (float x : {NAN, -INFINITY, lower[i]-1, upper[i]+1}) {
            Axes q = one;
            q[i] = x;
            assert(plan(initial, q, 80, limits, p) == Result::Invalid);
            assert(plan(q, one, 80, limits, p) == Result::Invalid);
        }
        for (float x : {NAN, INFINITY, -1.f, 0.f}) {
            auto invalid = limits;
            invalid.speed[i] = x;
            assert(plan(initial, mixed, 80, invalid, p) == Result::Invalid);
            invalid = limits;
            invalid.acceleration[i] = x;
            assert(plan(initial, mixed, 80, invalid, p) == Result::Invalid);
        }
    }
    std::mt19937 rng(20261222);
    auto random = [&](float lo, float hi){ return std::uniform_real_distribution<float>(lo, hi)(rng); };
    for (int n = 0; n < 10000; ++n) {
        Axes a, b;
        for (unsigned i = 0; i < 6; ++i) {
            a[i] = random(lower[i], upper[i]);
            b[i] = random(lower[i], upper[i]);
            limits.speed[i] = random(.01f, 100);
            limits.acceleration[i] = random(.01f, 1000);
        }
        const float pct = random(.01f, 100);
        assert(plan(a, b, pct, limits, p) == Result::Planned);
        assert(std::isfinite(p.seconds) && p.seconds > 0 && p.target == b);
        for (unsigned i = 0; i < 6; ++i) {
            const double d = std::fabs(double(b[i])-a[i])*ratio[i]/360;
            assert(std::isfinite(p.peak[i]) && p.peak[i] >= 0);
            assert(p.peak[i] <= double(limits.speed[i])*pct/100);
            assert(2.*p.peak[i]/p.seconds <= limits.acceleration[i]);
            assert(std::fabs(.5*p.peak[i]*p.seconds-d) < .00001);
        }
    }
    std::puts("PASS finite inputs, no-op and 10000 synchronized profiles within synthetic limits");
}

void protocolTests() {
    for (const char* bad : {"", "!STARTx", "x!STOP", "!HOME", "@1,2,3,4,5,6", "#SET",
            ">1,-75,180,0,0,0", ">1,-75,180,0,0,0,80,", ">1,-75,180,0,0,0,80junk",
            ">1,-75,180,0,0,0,101", "&1,-75,180,0,0,0,0", ">nan,-75,180,0,0,0,80",
            ">1,-75,180,0,0,0,inf", ">1,-75,180,0,0,0,1e9", ">171,-75,180,0,0,0,80"}) {
        Fixture f;
        f.start();
        assert(dispatch(f.ctrl, parse(">1,-75,180,0,0,0,80"), 1) == Result::Planned);
        assert(parse(bad).kind == Kind::Invalid);
        assert(dispatch(f.ctrl, parse(bad), 2) == Result::Invalid);
        assert(f.ctrl.tick(3) == Result::Latched && !f.ctrl.queued() && !f.bus.moves);
    }
    Lines lines;
    Command c;
    for (auto line : {std::string(96, 'x')+"!START", std::string("!START\0", 7)}) {
        for (char ch : line) assert(!lines.feed(ch, c));
        assert(lines.feed('\r', c) && c.kind == Kind::Invalid);
        assert(!lines.feed('\n', c));
    }
    assert(parse("&+1.0,-75,180,0,0,2,80.0").kind == Kind::MoveJ);
    Fixture f;
    f.start();
    assert(f.ctrl.request(initial, 80, 0) == Result::NoMove);
    assert(!f.ctrl.queued() && !f.bus.moves);
    assert(f.ctrl.request(one, 80, 1) == Result::Planned);
    assert(f.ctrl.request(mixed, 80, 2) == Result::Invalid);
    assert(!f.ctrl.queued() && !f.bus.moves && f.bus.disables == 1);
    Fixture drift;
    drift.start();
    assert(drift.ctrl.request(one, 80, 1) == Result::Planned);
    drift.sample(2, mixed);
    drift.sample(3);
    assert(drift.ctrl.tick(4) == Result::Fault && !drift.bus.moves);
    Fixture slow;
    slow.start();
    assert(slow.ctrl.request(one, .01f, 0) == Result::Invalid);
    assert(!slow.ctrl.queued() && !slow.bus.moves);
    Fixture invalid;
    invalid.start();
    Axes outside = one;
    outside[0] = 171;
    assert(invalid.ctrl.request(outside, 80, 1) == Result::Invalid);
    assert(!invalid.ctrl.queued() && !invalid.bus.moves);
    std::puts("PASS bad command, overflow or busy slot clears pending target; no replay");
}

void stopTests() {
    for (bool ok : {false, true}) {
        Fixture f;
        f.start();
        assert(f.ctrl.request(one, 80, 1) == Result::Planned);
        f.bus.disableOK = ok;
        assert(dispatch(f.ctrl, parse("!STOP"), 2) ==
               (ok ? Result::DisableRequested : Result::DisableFailed));
        assert(!f.ctrl.queued() && !f.ctrl.enabled() && f.bus.disables == 1);
        assert(f.ctrl.tick(3) == Result::Latched && !f.bus.moves);
        f.sample(4);
        assert(f.ctrl.enable(4) == Result::Latched);
    }
    Fixture f;
    f.start();
    assert(f.ctrl.request(one, 80, 1) == Result::Planned);
    assert(f.ctrl.tick(2) == Result::Submitted);
    f.sample(2, one);
    assert(f.ctrl.tick(2) == Result::Submitted); // same timestamp is insufficient
    f.sample(3);
    assert(f.ctrl.tick(3) == Result::Submitted); // new but wrong position
    f.sample(4, one);
    assert(f.axis(5, 0, 4, 0));
    assert(f.ctrl.tick(4) == Result::Submitted);
    f.sample(5, one);
    assert(f.ctrl.tick(5) == Result::Reached && f.bus.moves == 1);
    assert(f.ctrl.tick(6) == Result::Aligned && f.bus.moves == 1);
    Fixture tx;
    tx.start();
    tx.bus.sendOK = false;
    assert(tx.ctrl.request(one, 80, 1) == Result::Planned);
    assert(tx.ctrl.tick(2) == Result::Fault && tx.bus.disables == 1);
    assert(tx.ctrl.tick(3) == Result::Latched && tx.bus.moves == 1);
    for (bool keepalive : {false, true}) {
        Fixture t;
        t.start();
        assert(t.ctrl.request(one, 80, 0) == Result::Planned);
        assert(t.ctrl.tick(0) == Result::Submitted);
        const unsigned end = keepalive ? moveTimeoutMs : hostTimeoutMs;
        for (unsigned ms = 10; ms <= end; ms += 10) {
            t.sample(ms);
            if (keepalive) assert(t.ctrl.heartbeat(ms) == Result::Submitted);
            assert(t.ctrl.tick(ms) == Result::Submitted);
        }
        assert(t.ctrl.heartbeat(end+1) == Result::Fault);
        assert(t.bus.moves == 1 && t.bus.disables == 1);
    }
    std::puts("PASS STOP, failed disable, failed send, feedback after submit and watchdogs");
}

int main() {
    feedbackTests();
    plannerTests();
    protocolTests();
    stopTests();
}
