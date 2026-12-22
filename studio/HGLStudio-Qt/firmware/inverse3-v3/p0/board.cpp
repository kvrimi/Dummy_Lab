#include "protocol.hpp"
#include "common_inc.h"
#include "can.h"
#include "algorithms/kinematic/6dof_kinematic.h"
#include <cstdio>

// No writable robot subtree, no native motor endpoints.
static inline auto MakeObjTree() {
    return make_protocol_member_list(make_protocol_ro_property("serial_number", &serialNumber));
}
COMMIT_PROTOCOL

namespace {
using namespace p0;

// The only outgoing CAN payload is eight zero bytes. Never wait for a mailbox.
// Caller holds the task critical section. Keep one mailbox free for STOP.
enum class Frame : uint32_t { Disable = 0x01, Query = 0x23 };
bool trySend(Frame frame) {
    if (hcan1.State != HAL_CAN_STATE_LISTENING ||
        HAL_CAN_GetTxMailboxesFreeLevel(&hcan1) < (frame == Frame::Query ? 2u : 1u))
        return false;
    CAN_TxHeaderTypeDef header{};
    header.StdId = static_cast<uint32_t>(frame);
    header.IDE = CAN_ID_STD;
    header.RTR = CAN_RTR_DATA;
    header.DLC = 8;
    uint8_t zero[8]{};
    uint32_t box;
    return HAL_CAN_AddTxMessage(&hcan1, &header, zero, &box) == HAL_OK;
}

struct LockedOutput {
    bool alignAndEnable(const Axes&) { return false; }
    bool submit(const Plan&) { return false; }
    bool disable() { return trySend(Frame::Disable); }
} bus;

// No calibrated limits exist. An empty table is a second independent lock.
Controller<LockedOutput> ctrl(bus, Limits{});
Lines usb, uart4;

void respond(StreamSink& sink, const char* text) {
    sink.process_bytes(reinterpret_cast<const uint8_t*>(text), std::strlen(text), nullptr);
}

void command(const Command& c, StreamSink& sink) {
    if (c.kind != Kind::JointQuery && c.kind != Kind::PoseQuery) {
        taskENTER_CRITICAL();
        const Result result = dispatch(ctrl, c, HAL_GetTick());
        taskEXIT_CRITICAL();
        respond(sink, reply(result));
        return;
    }

    // CAN1 RX IRQ priority 5 is masked here. No formatting, FK or stream I/O
    // while copying the six axes and timestamps.
    taskENTER_CRITICAL();
    const Feedback snapshot = ctrl.feedback;
    const uint32_t now = HAL_GetTick();
    taskEXIT_CRITICAL();
    if (!snapshot.fresh(now)) return respond(sink, "error feedback\r\n");
    Axes a = snapshot.q;
    if (c.kind == Kind::PoseQuery) {
        DOF6Kinematic solver(.134f, .035f, .146f, .117f, .052f, .0625f);
        DOF6Kinematic::Joint6D_t q(a[0], a[1], a[2], a[3], a[4], a[5]);
        DOF6Kinematic::Pose6D_t pose{};
        if (!solver.SolveFK(q, pose)) return respond(sink, "error fk\r\n");
        a = {pose.X*1000, pose.Y*1000, pose.Z*1000, pose.A, pose.B, pose.C};
        for (float x : a) if (!std::isfinite(x)) return respond(sink, "error fk\r\n");
    }
    char line[96];
    const int n = std::snprintf(line, sizeof line, "ok %.2f %.2f %.2f %.2f %.2f %.2f\r\n",
                                a[0], a[1], a[2], a[3], a[4], a[5]);
    if (n <= 0 || n >= int(sizeof line)) return respond(sink, "error response\r\n");
    respond(sink, line);
}
} // namespace

void ASCII_protocol_parse_stream(const uint8_t* buffer, size_t len, StreamSink& sink) {
    Lines* lines = sink.channelType == StreamSink::CHANNEL_TYPE_USB ? &usb :
                   sink.channelType == StreamSink::CHANNEL_TYPE_UART4 ? &uart4 : nullptr;
    if (!lines) return;
    Command c;
    while (len--) if (lines->feed(*buffer++, c)) command(c, sink);
}

void OnCanMessage(CAN_context* ctx, CAN_RxHeaderTypeDef* h, uint8_t* data) {
    if (ctx && ctx->handle == &hcan1 && h)
        ctrl.receive(h->StdId, h->IDE == CAN_ID_STD && h->RTR == CAN_RTR_DATA,
                     data, h->DLC, HAL_GetTick());
}

void Main() {
    InitCommunication();
    for (;;) {
        taskENTER_CRITICAL();
        ctrl.tick(HAL_GetTick());
        trySend(Frame::Query);
        taskEXIT_CRITICAL();
        osDelay(10);
    }
}
