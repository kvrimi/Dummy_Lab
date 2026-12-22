#include "guard.h"
#include <string.h>
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
_Static_assert(sizeof(float)==4,"CAN requires binary32");
static bool active(const Guard *g){return g->mode==OUTWARD || g->mode==BACK;}
static bool closed(const Guard *g){return g->mode==FAULT || g->mode==DONE;}
void init_guard(Guard *g,bool permit){memset(g,0,sizeof *g);g->permitted=permit;}
void trip(Guard *g, Reason why){
    if(!closed(g)){g->mode=FAULT;g->reason=why;}
}
static void check(Guard *g,uint32_t now){
    if(g->len && now-g->fragment>=50)trip(g,FORMAT);
    if(g->mode!=READY && !active(g))return;
    if(!g->sampled || now-g->rx>=CAN_MS)trip(g,STALE);
    else if(now-g->tick>=20)trip(g,SCHED);
    else if(g->mode==READY){
        if(now-g->stage>=READY_MS)trip(g,TIME);
        if(abs(g->pos-g->zero)>50)trip(g,UNSTABLE);
    }else if(now-g->hb>=HOST_MS)trip(g,HOST);
    else if(now-g->stage>=RUN_MS)trip(g,TIME);
}
void feedback(Guard *g,uint32_t now,const Frame *f,unsigned dlc){
    check(g,now); // A late reply must never revive an expired lease.
    if(closed(g))return;
    if(!g->pending || f->id!=0xa3 || dlc!=8 || f->data[4]>1 || now-g->tx>=CAN_MS){
        trip(g,CAN_BAD);return;
    }
    g->pending=false;
    float turns;
    memcpy(&turns,f->data,4);
    if(!isfinite(turns)||fabsf(turns)>0.55f){trip(g,LIMIT);return;}
    int32_t p=(int32_t)(turns*360000.0f+(turns<0?-0.5f:0.5f));
    if(!g->sampled || now-g->rx>=CAN_MS || abs(p-g->stable)>50){
        g->stable_since=now;g->stable=p;g->count=0;
    }
    if(g->count<1000)g->count++;
    g->sampled=true;g->rx=now;g->pos=p;
    check(g,now);
    if(!active(g))return;
    if(abs(p-g->zero)>ENVELOPE){trip(g,LIMIT);return;}
    uint32_t elapsed=now-g->window;
    // 50 ms average, 9 deg/s plus 0.05 deg quantisation margin.
    if(elapsed>=50){
        if(abs(p-g->anchor)>(int32_t)(9*elapsed+50)){trip(g,SPEED);return;}
        g->window=now;g->anchor=p;
    }
    if(abs(p-g->target)>MAX_TRACK){trip(g,TRACK);return;}
    int32_t end=g->zero+(g->mode==OUTWARD?g->dir*STROKE:0);
    if(g->target==end && abs(p-end)<=80 && f->data[4]){
        if(++g->settled>=5){
            g->mode=g->mode==OUTWARD?BACK:DONE;
            g->settled=0;
        }
    }else g->settled=0;
}
static void command(Guard *g,uint32_t now){
    check(g,now);
    const char *s=g->line;
    if(!strcmp(s,"STATUS"))return;
    if(!strcmp(s,"STOP")){trip(g,STOPPED);return;}
    if(closed(g))return;
    if(!g->permitted){trip(g,LOCKED);return;}
    if(g->mode==IDLE && (!strcmp(s,"PREP +")||!strcmp(s,"PREP -"))){
        if(!g->sampled || now-g->rx>=CAN_MS || g->count<40 ||
           now-g->stable_since<500 || abs(g->pos)>180000){trip(g,UNSTABLE);return;}
        g->dir=s[5]=='+'?1:-1;
        g->zero=g->target=g->pos;
        g->stage=now;g->mode=READY;
        return;
    }
    if(g->mode==READY && now-g->stage>=100 && !strcmp(s,"GO J1")){
        g->mode=OUTWARD;g->stage=g->hb=g->window=now;
        g->anchor=g->pos;return;
    }
    if(active(g) && !strncmp(s,"HB ",3) && strlen(s)==6){
        char expected[12];
        snprintf(expected,sizeof expected,"HB %03u",g->seq);
        if(!strcmp(s,expected)){g->hb=now;g->seq++;return;}
    }
    trip(g,ORDER);
}
bool byte_in(Guard *g,uint32_t now,char c){
    if(!g->len)g->fragment=now;
    check(g,now);
    if(c=='\n'){
        g->line[g->len]=0;g->len=0;
        command(g,now);return true;
    }
    if(c<32 || c>126 || g->len>=sizeof g->line-1){
        g->len=0;trip(g,FORMAT);return true;
    }
    g->line[g->len++]=c;return false;
}
bool advance(Guard *g,uint32_t now,Frame *f){
    check(g,now);
    if(g->started && now-g->tick<PERIOD)return false;
    g->started=true;g->tick=now;
    memset(f,0,sizeof *f);
    if(g->pending && now-g->tx>=CAN_MS)trip(g,STALE);
    if(closed(g)){
        g->pending=false;
        if(!g->permitted)return false;
        f->id=0x81; // node 1, payload entirely zero: request STOP mode
        return true;
    }
    if(g->pending)return false;
    if(active(g) && abs(g->pos-g->target)>MAX_TRACK-STEP){
        trip(g,TRACK);f->id=0x81;return true;
    }
    g->pending=true;g->tx=now;
    if(!active(g)){f->id=0xa3;return true;}
    // No standalone enable or velocity frames. Limit every single position packet.
    int32_t end=g->zero+(g->mode==OUTWARD?g->dir*STROKE:0);
    int32_t rem=end-g->target;
    g->target+=rem>STEP?STEP:rem< -STEP?-STEP:rem;
    if(abs(g->target-g->zero)>STROKE){trip(g,LIMIT);f->id=0x81;return true;}
    float turns=g->target/360000.0f, cap=1.0f/60.0f;
    f->id=0x87;
    memcpy(f->data,&turns,4);memcpy(f->data+4,&cap,4);
    return true;
}
bool allowed(const Frame *f,bool permit){
    static const uint8_t empty[8]={0};
    if(f->id==0xa3)return !memcmp(f->data,empty,8);
    if(!permit)return false;
    if(f->id==0x81)return !memcmp(f->data,empty,8);
    float p,v;
    memcpy(&p,f->data,4);memcpy(&v,f->data+4,4);
    return f->id==0x87 && isfinite(p) && fabsf(p)<=0.54f && v==1.0f/60.0f;
}
int report(const Guard *g,uint32_t now,char *s,unsigned n){
    return snprintf(s,n,"J1 %s m%d e%d p%ld t%ld age%lu h%u\n",
      g->permitted?"SIM":"LOCK",g->mode,g->reason,(long)g->pos,(long)g->target,
      (unsigned long)(g->sampled?now-g->rx:UINT32_MAX),g->seq);
}
