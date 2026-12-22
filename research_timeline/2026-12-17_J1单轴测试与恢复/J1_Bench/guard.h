#ifndef J1_GUARD_H
#define J1_GUARD_H
#include <stdint.h>
#include <stdbool.h>
typedef struct { uint32_t id; uint8_t data[8]; } Frame;
typedef enum { IDLE, READY, OUTWARD, BACK, DONE, FAULT } Mode;
typedef enum { NONE, LOCKED, FORMAT, ORDER, STALE, LINK, HOST, LIMIT, SPEED,
               TRACK, TIME, STOPPED, SCHED, CAN_BAD, UNSTABLE } Reason;
enum { PERIOD=10, CAN_MS=35, HOST_MS=150, STEP=60, STROKE=12000,
       ENVELOPE=12500, MAX_TRACK=500, READY_MS=1000, RUN_MS=5000 };
typedef struct {
    Mode mode;
    Reason reason;
    bool permitted, sampled, pending, started;
    uint32_t fragment, rx, tx, hb, stage, tick, window, stable_since;
    int32_t pos, zero, target, anchor, stable;
    int dir;
    unsigned seq, count, settled;
    char line[32];
    unsigned len;
} Guard;
void init_guard(Guard*,bool);
void trip(Guard*,Reason);
void feedback(Guard*,uint32_t,const Frame*,unsigned);
bool advance(Guard*,uint32_t,Frame*);
bool byte_in(Guard*,uint32_t,char);
bool allowed(const Frame*,bool);
int report(const Guard*,uint32_t,char*,unsigned);
#endif
