#pragma once
#include "motion.hpp"

namespace p0 {
enum class Kind { Invalid, Stop, Start, JointQuery, PoseQuery, MoveJ };
struct Command {
    Kind kind = Kind::Invalid;
    Axes target{};
    float percent = 0;
};

// Bounded decimal grammar for the offline exercise. No exponent, hex or
// locale-dependent conversions. Do not silently reuse a prior speed.
inline bool decimal(const char*& p, float& value) {
    const bool negative = *p == '-';
    if (negative || *p == '+') ++p;
    const char* first = p;
    unsigned n = 0, scale = 1;
    while (*p >= '0' && *p <= '9') {
        if (p - first == 4) return false;
        n = n * 10 + (*p++ - '0');
    }
    if (p == first) return false;
    if (*p == '.') {
        ++p;
        while (*p >= '0' && *p <= '9') {
            if (scale == 10000) return false;
            scale *= 10;
            n = n * 10 + (*p++ - '0');
        }
        if (scale == 1) return false;
    }
    value = (negative ? -float(n) : float(n)) / scale;
    return true;
}

inline Command parse(const char* p) {
    if (!std::strcmp(p, "!STOP") || !std::strcmp(p, "!DISABLE")) return {Kind::Stop};
    if (!std::strcmp(p, "!START")) return {Kind::Start};
    if (!std::strcmp(p, "#GETJPOS")) return {Kind::JointQuery};
    if (!std::strcmp(p, "#GETLPOS")) return {Kind::PoseQuery};
    if (*p != '>' && *p != '&') return {};
    ++p;
    Command c{Kind::MoveJ};
    for (unsigned i = 0; i < 6; ++i) {
        if (!decimal(p, c.target[i]) || !inRange(i, c.target[i]) || *p != ',') return {};
        ++p;
    }
    if (!decimal(p, c.percent) || c.percent <= 0 || c.percent > 100 || *p) return {};
    return c;
}

struct Lines {
    char buffer[96]{};
    unsigned used = 0;
    bool discard = false;
    bool feed(uint8_t ch, Command& out) {
        if (ch == '\r' || ch == '\n') {
            if (!discard && !used) return false;
            buffer[used] = 0;
            out = discard ? Command{} : parse(buffer);
            used = 0;
            discard = false;
            return true;
        }
        if (ch < 32 || ch > 126 || used >= sizeof(buffer)-1) discard = true;
        if (!discard) buffer[used++] = char(ch);
        return false;
    }
};

template<class Output>
Result dispatch(Controller<Output>& ctrl, const Command& c, uint32_t now) {
    switch (c.kind) {
    case Kind::Stop: return ctrl.stop();
    case Kind::Start: return ctrl.enable(now);
    case Kind::MoveJ: return ctrl.request(c.target, c.percent, now);
    default: return ctrl.fail(Result::Invalid);
    }
}

inline const char* reply(Result r) {
    switch (r) {
    case Result::DisableRequested: return "disable requested unconfirmed\r\n";
    case Result::DisableFailed: return "error disable failed\r\n";
    case Result::Latched: return "error latched\r\n";
    case Result::Locked: return "error locked\r\n";
    case Result::MissingFeedback: return "error feedback\r\n";
    case Result::Invalid: return "error invalid\r\n";
    case Result::Aligned: return "aligned\r\n";
    case Result::Planned: return "planned\r\n";
    case Result::Submitted: return "submitted\r\n";
    case Result::Reached: return "reached\r\n";
    case Result::NoMove: return "no move\r\n";
    default: return "error fault\r\n";
    }
}
} // namespace p0
