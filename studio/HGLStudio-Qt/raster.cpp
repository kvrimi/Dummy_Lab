#include <cmath>
#include <algorithm>
#include <cstdint>
#include <vector>
using namespace std;
struct Point{float x,y,z,light,gloss;};
extern "C" __declspec(dllexport) void paint(uint32_t* pixels,int w,int h,const float* matrix,
 const float* src,int n,const int* idx,int count,int shell,int ghost){
 vector<float> zbuf(w*h,-1.e20f);
 vector<Point> p(n);
 for(int i=0;i<n;i++,src+=9){
  if(!shell && src[8]) continue;
  const float* m=matrix+int(src[6])*12;
  auto dot=[&](int r,int k){return m[r]*src[k]+m[r+1]*src[k+1]+m[r+2]*src[k+2];};
  Point& a=p[i];a.x=dot(0,0)+m[3];a.y=dot(4,0)+m[7];a.z=dot(8,0)+m[11];
  float x=dot(0,3),y=dot(4,3),z=dot(8,3);
  float norm=1.f/sqrtf(x*x+y*y+z*z+1.e-10f);x*=norm;y*=norm;z*=norm;
  float light=-.43f*x-.69f*y+.58f*z;
  a.light=.57f+.53f*max(0.f,light)+.16f*max(0.f,.87f*x-.36f*y-.23f*z);
  float spec=max(0.f,-.24f*x-.39f*y+.886f*z);
  spec*=spec;spec*=spec;spec*=spec;spec*=spec;
  a.gloss=spec*spec*37.f+8.f*max(0.f,-y);
 }
 src-=n*9;
 for(int i=0;i<count;i+=3){
  int k=idx[i];if(!shell&&src[9*k+8])continue;
  Point a=p[k],b=p[idx[i+1]],c=p[idx[i+2]];
  float dx=b.x-a.x,dy=b.y-a.y,ex=c.x-a.x,ey=c.y-a.y,det=dx*ey-dy*ex;
  if(fabs(det)<.00005f)continue;
  int x0=max(0,(int)ceil(min({a.x,b.x,c.x}))),x1=min(w-1,(int)floor(max({a.x,b.x,c.x})));
  int y0=max(0,(int)ceil(min({a.y,b.y,c.y}))),y1=min(h-1,(int)floor(max({a.y,b.y,c.y})));
  if(x1<x0||y1<y0)continue;
  int rgb=int(src[9*k+7]);
  float inv=1.f/det;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
   float u=((x-a.x)*ey-(y-a.y)*ex)*inv,v=((y-a.y)*dx-(x-a.x)*dy)*inv,l=1-u-v;
   if(min({l,u,v})<-.0001f)continue;
   float depth=l*a.z+u*b.z+v*c.z;int j=y*w+x;
   if(depth<zbuf[j])continue;
   zbuf[j]=depth;
   float light=l*a.light+u*b.light+v*c.light,s=l*a.gloss+u*b.gloss+v*c.gloss;
   auto channel=[&](int shift){return min(255,int(((rgb>>shift)&255)*light+s));};
   pixels[j]=ghost?0x7afa9325u:0xff000000u|(channel(16)<<16)|(channel(8)<<8)|channel(0);
  }
 }
}
