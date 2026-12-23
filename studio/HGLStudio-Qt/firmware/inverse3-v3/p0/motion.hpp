#pragma once

// Shared by the offline firmware target and the host test. No HAL or RTOS here.
// The caller serializes access to feedback, command and tick.
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>

#ifdef __FAST_MATH__
#error P0 requires IEEE finite checks. Disable fast-math.
#endif

namespace p0 {
using Axes = std::array<float, 6>;
constexpr Axes initial{0, -75, 180, 0, 0, 0};
constexpr Axes lower{-170, -75, 35, -180, -120, -720};
constexpr Axes upper{170, 90, 180, 180, 120, 720};
constexpr Axes ratio{50, 50, 50, 50, 50, 1};
constexpr Axes direction{1, -1, 1, -1, -1, 1};

// Offline test windows, not calibrated bus timing or drive specifications.
constexpr uint32_t maxAgeMs = 50, maxSkewMs = 15, hostTimeoutMs = 250;
constexpr uint32_t moveTimeoutMs = 5000;
constexpr float positionTolerance = .01f; // degrees, synthetic feedback only

inline bool inRange(unsigned i, float q) {
    return std::isfinite(q) && lower[i] <= q && q <= upper[i];
}

struct Feedback {
    Axes q{};
    std::array<uint32_t, 6> at{};
    uint8_t seen = 0, finished = 0;

    // Standard data frames only. 0x23 is the only source of joint freshness.
    bool receive(uint32_t id, bool standardData, const uint8_t* data, unsigned dlc, uint32_t now) {
        const unsigned node = id >> 7;
        if (!standardData || node < 1 || node > 6 || (id & 127) != 0x23) return false;
        const unsigned i = node - 1;
        const unsigned bit = 1u << i;
        seen &= ~bit;
        finished &= ~bit;
        if (!data || dlc < 5 || dlc > 8 || data[4] > 1) return false;
        float turns;
        std::memcpy(&turns, data, sizeof turns);
        const float value = initial[i] + direction[i] * (turns / ratio[i] * 360.f);
        if (!inRange(i, value)) return false;
        q[i] = value;
        at[i] = now;
        seen |= bit;
        if (data[4]) finished |= bit;
        return true;
    }

    bool fresh(uint32_t now) const {
        if (seen != 63) return false;
        uint32_t youngest = maxAgeMs, oldest = 0;
        for (unsigned i = 0; i < 6; ++i) {
            const uint32_t age = now - at[i]; // unsigned subtraction tolerates tick rollover
            if (age > maxAgeMs || !inRange(i, q[i])) return false;
            if (age < youngest) youngest = age;
            if (age > oldest) oldest = age;
        }
        return oldest - youngest <= maxSkewMs;
    }
};

struct Limits {
    Axes speed{};        // motor revolutions/s
    Axes acceleration{}; // motor revolutions/s^2
    bool valid() const {
        for (unsigned i = 0; i < 6; ++i)
            if (!std::isfinite(speed[i]) || speed[i] <= 0 ||
                !std::isfinite(acceleration[i]) || acceleration[i] <= 0) return false;
        return true;
    }
};

struct Plan {
    Axes target{}, peak{};
    float seconds = 0;
};

enum class Result {
    Invalid, Locked, MissingFeedback, Latched, Aligned, Planned, NoMove,
    Submitted, Reached, DisableRequested, DisableFailed, Fault
};

// Symmetric triangular motor profiles. T >= 2d/v and T >= 2 sqrt(d/a).
// No conversion to a drive's unverified velocity-limit units.
inline Result plan(const Axes& from, const Axes& to, float percent,
                   const Limits& limits, Plan& out) {
    out = {};
    if (!limits.valid() || !std::isfinite(percent) || percent <= 0 || percent > 100)
        return Result::Invalid;
    Axes distance{};
    float duration = 0;
    for (unsigned i = 0; i < 6; ++i) {
        if (!inRange(i, from[i]) || !inRange(i, to[i])) return Result::Invalid;
        const float d = std::fabs(to[i] - from[i]) * ratio[i] / 360.f;
        if (from[i] != to[i] && d == 0) return Result::Invalid;
        const float cap = limits.speed[i] * (percent * .01f);
        if (!(cap > 0)) return Result::Invalid;
        const float velocityTime = 2 * d / cap;
        const float accelTime = 2 * std::sqrt(d / limits.acceleration[i]);
        if (velocityTime > duration) duration = velocityTime;
        if (accelTime > duration) duration = accelTime;
        distance[i] = d;
    }
    if (from == to) return Result::NoMove;
    // Round the shared time up slightly before checking the serialized floats.
    duration *= 1.000001f;
    if (!std::isfinite(duration) || duration <= 0) return Result::Invalid;
    Axes peak{};
    for (unsigned i = 0; i < 6; ++i) {
        const float speed = 2 * distance[i] / duration;
        if (!std::isfinite(speed) || (distance[i] > 0 && speed <= 0) ||
            speed > limits.speed[i] * (percent * .01f) ||
            2 * speed / duration > limits.acceleration[i]) return Result::Invalid;
        peak[i] = speed;
    }
    out = {to, peak, duration};
    return Result::Planned;
}

// One pending plan, consumed once. No queue of unverified strings or periodic
// resend. Only a recording test double implements enable and motion submission.
template<class Output>
class Controller {
    Output& output;
    const Limits limits;
    Plan pending{};
    uint32_t hostAt = 0, sentAt = 0;
    float requestedSpeed = 0;
    bool armed = false, stopped = false, waiting = false;
    Axes aligned{};
    bool lost = false;
    bool atTarget() const {
        if (feedback.finished != 63) return false;
        for (unsigned i = 0; i < 6; ++i)
            if (std::fabs(feedback.q[i] - aligned[i]) > positionTolerance) return false;
        return true;
    }
    bool expired(uint32_t now) const {
        return lost || now - hostAt > hostTimeoutMs || !feedback.fresh(now) ||
               (waiting && now - sentAt > moveTimeoutMs) || (!waiting && !atTarget());
    }
public:
    Feedback feedback;
    Controller(Output& bus, const Limits& bounds) : output(bus), limits(bounds) {}
    bool enabled() const { return armed; }
    bool latched() const { return stopped; }
    bool queued() const { return pending.seconds > 0; }

    // Invalidate a missed interval even if fresh frames arrive before the next tick.
    // The ISR only records the fault. The task owns the disable request.
    bool receive(uint32_t id, bool standardData, const uint8_t* data, unsigned dlc, uint32_t now) {
        if (armed && !feedback.fresh(now)) lost = true;
        const bool accepted = feedback.receive(id, standardData, data, dlc, now);
        if (armed && (feedback.seen != 63 || (!waiting && !atTarget()))) lost = true;
        return accepted;
    }

    Result stop() {
        armed = false;
        stopped = true;
        waiting = false;
        pending = {};
        aligned = {};
        feedback = {};
        // Do not plan a zero-length move. A mailbox receipt is not a drive ACK.
        return output.disable() ? Result::DisableRequested : Result::DisableFailed;
    }

    Result fail(Result reason) {
        pending = {};
        if ((armed || waiting) && stop() == Result::DisableFailed) return Result::DisableFailed;
        return reason;
    }

    Result enable(uint32_t now) {
        if (stopped) return Result::Latched;
        if (armed) return fail(Result::Invalid);
        if (!limits.valid()) return Result::Locked;
        if (!feedback.fresh(now) || feedback.finished != 63) return Result::MissingFeedback;
        aligned = feedback.q;
        pending = {};
        if (!output.alignAndEnable(aligned)) return stop() == Result::DisableFailed ?
            Result::DisableFailed : Result::Fault;
        hostAt = now;
        armed = true;
        return Result::Aligned;
    }

    Result request(const Axes& target, float speed, uint32_t now) {
        if (stopped) return Result::Latched;
        if (!armed) return Result::Locked;
        if (waiting || queued()) return fail(Result::Invalid);
        if (expired(now)) return fail(Result::Fault);
        const Result result = plan(feedback.q, target, speed, limits, pending);
        if (result == Result::Invalid || pending.seconds * 1000 >= moveTimeoutMs)
            return fail(Result::Invalid);
        requestedSpeed = speed;
        hostAt = now;
        return result;
    }

    // Only a simulated, validated keepalive can renew this lease.
    Result heartbeat(uint32_t now) {
        if (!armed) return stopped ? Result::Latched : Result::Locked;
        if (expired(now)) return fail(Result::Fault);
        hostAt = now;
        return waiting ? Result::Submitted : (queued() ? Result::Planned : Result::Aligned);
    }

    Result tick(uint32_t now) {
        if (stopped) return Result::Latched;
        if (!armed) return Result::Locked;
        if (expired(now)) return fail(Result::Fault);
        if (waiting) {
            if (!atTarget()) return Result::Submitted;
            for (unsigned i = 0; i < 6; ++i)
                if (now - feedback.at[i] >= now - sentAt) return Result::Submitted;
            waiting = false;
            return Result::Reached;
        }
        if (!queued()) return Result::Aligned;
        Plan checked;
        const auto target = pending.target;
        pending = {};
        const Result r = plan(feedback.q, target, requestedSpeed, limits, checked);
        if (r == Result::NoMove) return r;
        if (r != Result::Planned || checked.seconds * 1000 >= moveTimeoutMs ||
            !output.submit(checked)) return fail(Result::Fault);
        aligned = checked.target;
        waiting = true;
        sentAt = now;
        return Result::Submitted;
    }

};
} // namespace p0
