#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
using Vec=std::array<double,6>;
using Mat=std::array<std::array<double,4>,4>;
constexpr double rad=3.14159265358979323846/180.0;
Mat mul(const Mat& a,const Mat& b){
    Mat c{};
    for(int i=0;i<4;i++)for(int j=0;j<4;j++)
        for(int k=0;k<4;k++)c[i][j]+=a[i][k]*b[k][j];
    return c;
}
// Standard DH: Rz(theta) Tz(d) Tx(a) Rx(alpha). mm, degrees.
// Input is controller joint angles. No motor ratio or direction applied twice.
Mat fk(const Vec& q){
    constexpr Vec offset={0,-90,90,0,0,0}, d={134,0,0,117,0,62.5};
    constexpr Vec a={35,146,-52,0,0,0}, alpha={-90,0,90,-90,90,0};
    Mat T{};
    for(int i=0;i<4;i++)T[i][i]=1;
    for(int i=0;i<6;i++){
        double t=(q[i]+offset[i])*rad, u=alpha[i]*rad;
        double c=cos(t),s=sin(t),C=cos(u),S=sin(u);
        Mat A={{{c,-s*C,s*S,a[i]*c},{s,c*C,-c*S,a[i]*s},
                {0,S,C,d[i]},{0,0,0,1}}};
        T=mul(T,A);
    }
    return T;
}
Vec pose(const Mat& t){
    double x,y,z;
    if(std::abs(t[2][0])>=0.9999){
        x=atan2(t[0][1],t[1][1])*(t[2][0]<0?1:-1);
        y=t[2][0]<0?90*rad:-90*rad; z=0;
    }else{
        x=atan2(t[2][1],t[2][2]);
        y=atan2(-t[2][0],hypot(t[0][0],t[1][0]));
        z=atan2(t[1][0],t[0][0]);
    }
    return {t[0][3],t[1][3],t[2][3],x/rad,y/rad,z/rad};
}
int main(int argc,char** argv){
    Vec q={0.30,-78.31,180.12,1.46,-1.55,1.56};
    if(argc!=1 && argc!=7){std::cerr<<"Expected six joint angles in degrees\n";return 2;}
    if(argc==7)for(int i=0;i<6;i++){
        std::string arg=argv[i+1];size_t n=0;
        try{q[i]=std::stod(arg,&n);}catch(...){return 2;}
        if(n!=arg.size()||!std::isfinite(q[i])||std::abs(q[i])>3600)return 2;
    }
    std::cout<<std::fixed<<std::setprecision(8);
    for(double x:pose(fk(q)))std::cout<<x<<" ";
    std::cout<<"\n";
}
