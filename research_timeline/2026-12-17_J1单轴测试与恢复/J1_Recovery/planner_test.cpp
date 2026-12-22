#include "motion_planner.h"
#include <cstdio>
// No HAL, COM, USB, CAN or real actuator. Simulate retained setpoints only.
int main(){
    MotionPlanner p{};
    MotionPlanner::Config_t c{};
    c.ratedVelocity=853; // floor(51200/60)
    c.ratedVelocityAcc=100*51200;
    c.ratedCurrentAcc=2000;
    p.AttachConfig(&c);
    p.positionTracker.NewTask(0,0);
    p.velocityTracker.NewTask(0);
    const int finalPosition=1706;
    std::puts("ms,position_counts,position_speed_counts_s,velocity_mode_counts_s");
    for(int tick=1;tick<=60000;tick++){
        p.positionTracker.CalcSoftGoal(finalPosition);
        p.velocityTracker.CalcSoftGoal(853);
        if(tick==200||tick==4000||tick==5000||tick%10000==0)
            std::printf("%d,%d,%d,%d\n",tick/20,p.positionTracker.go_location,
                        p.positionTracker.go_velocity,p.velocityTracker.goVelocity);
        if(tick==10000 && (p.positionTracker.go_velocity<=0||p.velocityTracker.goVelocity<=0))return 1;
    }
    return (p.velocityTracker.goVelocity==853 && p.positionTracker.go_location==finalPosition)?0:2;
}
