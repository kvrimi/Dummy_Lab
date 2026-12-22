#include "guard.h"
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define REQUIRE(x) do {if(!(x)){fprintf(stderr,"FAIL line %d %s\n",__LINE__,#x);exit(1);}}while(0)
static Guard g;
static Frame tx;
static uint32_t t;
static void line(const char *s){
    while(*s)byte_in(&g,t,*s++);
    REQUIRE(byte_in(&g,t,'\n'));
}
static void rx(float turns, int done){
    Frame f={.id=0xa3};memcpy(f.data,&turns,4);f.data[4]=(uint8_t)done;
    feedback(&g,t,&f,8);
}
static void step(void){
    t+=10;
    REQUIRE(advance(&g,t,&tx));
    REQUIRE(allowed(&tx,g.permitted));
}
static void settle(int p,uint32_t start){
    init_guard(&g,true);t=start;
    for(int i=0;i<52;i++){step();REQUIRE(tx.id==0xa3);rx(p/360000.f,0);}
    REQUIRE(g.mode==IDLE && g.pos==p);
}
static void start(int dir){
    line(dir>0?"PREP +":"PREP -");REQUIRE(g.mode==READY);
    for(int i=0;i<10;i++){step();REQUIRE(tx.id==0xa3);rx(g.zero/360000.f,0);}
    line("GO J1");REQUIRE(g.mode==OUTWARD);
}
static void setup(void){settle(17700,0);start(1);}
static void beat(void){
    char s[24];snprintf(s,sizeof s,"HB %03u",g.seq);line(s);
}
static void fault(Reason e){
    REQUIRE(g.mode==FAULT && g.reason==e);
    line("GO J1");line("PREP +");line("HB 000");
    step();REQUIRE(tx.id==0x81 && g.mode==FAULT && g.reason==e);
}
static void roundtrip(int dir,int p,uint32_t start_time,FILE *log){
    settle(p,start_time);start(dir);
    int prev=p,peak=0;
    for(int i=0;i<490;i++){
        if(i%5==0)beat();
        step();REQUIRE(tx.id==0x87 && !allowed(&tx,false));
        float pos,v;memcpy(&pos,tx.data,4);memcpy(&v,tx.data+4,4);
        int m=(int)lroundf(pos*360000);
        REQUIRE(abs(m-prev)<=60 && abs(m-p)<=12000 && (m-p)*dir>=0);
        REQUIRE(fabsf(v*60-1)<0.00001f);
        if(abs(m-p)>peak)peak=abs(m-p);
        // Quantise to 51200 subdivision counts per revolution.
        float sensed=roundf(pos*51200)/51200;
        rx(sensed,1);
        if(log)fprintf(log,"%d,%d,%ld,%.6f\n",(i+1)*10,m-p,(long)(g.pos-p),v*60);
        prev=m;
        if(g.mode==DONE)break;
    }
    REQUIRE(g.mode==DONE && peak==12000 && prev==p);
    step();REQUIRE(tx.id==0x81);
    line("PREP +");REQUIRE(g.mode==DONE);
}
int main(void){
    FILE *log=fopen("build/trace.csv","w");REQUIRE(log);
    fprintf(log,"time_ms,target_mdeg,model_mdeg,cap_rpm\n");
    roundtrip(1,17700,0,log);fclose(log);
    for(int p=-180000;p<=180000;p+=1000)
        for(int d=-1;d<=1;d+=2)roundtrip(d,p,UINT32_MAX-900,NULL);
    puts("PASS 723 simulated cycles, both directions, quantisation and clock wrap");
    init_guard(&g,false);t=0;step();REQUIRE(tx.id==0xa3);
    line("PREP +");line("GO J1");REQUIRE(g.reason==LOCKED && !advance(&g,t+10,&tx));
    char status[80];REQUIRE(report(&g,t,status,sizeof status)>0 && strstr(status,"LOCK"));
    for(unsigned i=0;i<2048;i++){
        Frame f={.id=i};REQUIRE(allowed(&f,false)==(i==0xa3));
        REQUIRE(allowed(&f,true)==(i==0xa3 || i==0x81));
        f.data[0]=1;REQUIRE(!allowed(&f,false)&&!allowed(&f,true));
    }
    puts("PASS locked output filter, all 2048 standard IDs, nonzero enable rejected");
    setup();for(int i=0;i<14;i++){step();rx(g.target/360000.f,1);line("STATUS");}
    t+=10;beat();fault(HOST);
    setup();step();t+=10;REQUIRE(!advance(&g,t,&tx));t+=10;REQUIRE(!advance(&g,t,&tx));
    t+=4;REQUIRE(!advance(&g,t,&tx) && g.mode==OUTWARD);t++;rx(0,1);fault(STALE);
    setup();t+=20;REQUIRE(advance(&g,t,&tx));fault(SCHED);
    setup();trip(&g,LINK);fault(LINK);
    setup();line("HB 000");line("HB 000");fault(ORDER);
    setup();line("STOP");fault(STOPPED);
    puts("PASS host 150 ms, CAN 35 ms, scheduler 20 ms, link fault, replay and stop");
    setup();step();rx(NAN,0);fault(LIMIT);
    setup();step();rx(INFINITY,0);fault(LIMIT);
    setup();step();rx((g.zero+12501)/360000.f,0);fault(LIMIT);
    setup();step();rx((g.zero-12501)/360000.f,0);fault(LIMIT);
    setup();for(int i=0;i<5;i++){step();rx((g.zero+110*(i+1))/360000.f,0);}fault(SPEED);
    setup();for(int i=0;i<9;i++){step();if(tx.id==0x87)rx(g.zero/360000.f,0);}fault(TRACK);
    setup();step();Frame bad={.id=0x123};feedback(&g,t,&bad,8);fault(CAN_BAD);
    setup();step();bad.id=0xa3;feedback(&g,t,&bad,4);fault(CAN_BAD);
    setup();step();rx(0,7);fault(CAN_BAD);
    setup();rx(0,0);fault(CAN_BAD);
    puts("PASS non-finite, travel, speed, stall, wrong node, DLC, status and unsolicited CAN");
    init_guard(&g,true);line("PREP +");fault(UNSTABLE);
    settle(0,0);line("PREP +");step();rx(0.001f,0);fault(UNSTABLE);
    settle(0,0);line("PREP -");
    for(int i=0;i<100;i++){step();if(tx.id==0xa3)rx(0,0);}fault(TIME);
    setup();for(int i=0;i<500;i++){if(i%5==0)beat();step();if(tx.id==0x87)rx(g.target/360000.f,0);}fault(TIME);
    settle(0,0);line("PREP +");line("GO J1");fault(ORDER);
    setup();byte_in(&g,t,'H');
    for(int i=0;i<5;i++){step();if(tx.id==0x87)rx(g.target/360000.f,1);}
    fault(FORMAT);
    setup();line("HB 001");fault(ORDER);
    setup();line("GO J1");fault(ORDER);
    setup();line("!START");fault(ORDER);
    setup();line("HB 000\r");fault(FORMAT);
    setup();line("0123456789012345678901234567890123456789");fault(FORMAT);
    puts("PASS preflight, drift, 1 s prepare / 5 s run expiry, legacy, fragmented, coalesced and malformed commands");
    return 0;
}


