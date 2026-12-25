// 三维格子里的 A* 走线。dist=到最近实体的距离(mm)，wd=到最近已走线外皮的距离(mm)，ex=额外代价，zone=1 禁入
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float f;int i;}N;
static N*hp;static int hn,hc;
static void push(float f,int i){if(hn==hc){hc=hc?hc*2:1<<18;hp=realloc(hp,hc*sizeof(N));}int k=hn++;while(k){int p=(k-1)/2;if(hp[p].f<=f)break;hp[k]=hp[p];k=p;}hp[k].f=f;hp[k].i=i;}
static N pop(){N r=hp[0],l=hp[--hn];int k=0;for(;;){int c=2*k+1;if(c>=hn)break;if(c+1<hn&&hp[c+1].f<hp[c].f)c++;if(hp[c].f>=l.f)break;hp[k]=hp[c];k=c;}hp[k]=l;return r;}
int route(int nx,int ny,int nz,const float*dist,const float*wd,const float*ex,const unsigned char*zone,float h,int s,int t,float r,float clr,float relax,float bundle,int*out,int maxn){
 int n=nx*ny*nz;float*g=malloc(n*sizeof(float));int*pr=malloc(n*sizeof(int));for(int i=0;i<n;i++)g[i]=1e30f;
 int tx=t%nx,ty=(t/nx)%ny,tz=t/(nx*ny),sx=s%nx,sy=(s/nx)%ny,sz=s/(nx*ny);hn=0;g[s]=0;pr[s]=-1;push(0,s);int ok=0;const float lo=.5f;float rr=relax/h;rr*=rr;
 while(hn){N c=pop();int i=c.i;int x=i%nx,y=(i/nx)%ny,z=i/(nx*ny);float hh=sqrtf((x-tx)*(x-tx)+(y-ty)*(y-ty)+(z-tz)*(z-tz))*h*lo;if(c.f>g[i]+hh+1e-3f)continue;if(i==t){ok=1;break;}
  for(int dz=-1;dz<=1;dz++)for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){if(!dx&&!dy&&!dz)continue;int X=x+dx,Y=y+dy,Z=z+dz;if(X<0||Y<0||Z<0||X>=nx||Y>=ny||Z>=nz)continue;int j=X+nx*(Y+ny*Z);if(zone[j])continue;
   float d=dist[j],w=wd[j];float ds=(X-sx)*(X-sx)+(Y-sy)*(Y-sy)+(Z-sz)*(Z-sz),dt=(X-tx)*(X-tx)+(Y-ty)*(Y-ty)+(Z-tz)*(Z-tz);int near=ds<rr||dt<rr;float need=r+clr;float pen=0;
   if(d<need){if(!near||d<=0.05f)continue;pen+=9.f*(need-d)/need;if(d<r)pen+=30.f*(r-d)/r;} if(w<r){if(!near||w<-0.25f)continue;pen+=2.f*(r-w)/r;}
   if(d<need+1.0f&&d>=need)pen+=.5f*(1-(d-need));
   float c1=1.f+pen+ex[j]; if(w<r+.9f&&w>=r-.01f)c1*=bundle;                      // 挨着已有的线走更便宜 → 自然成束
   float st=sqrtf(dx*dx+dy*dy+dz*dz)*h*(c1<lo?lo:c1),G=g[i]+st;if(G<g[j]-1e-5f){g[j]=G;pr[j]=i;float H=sqrtf((X-tx)*(X-tx)+(Y-ty)*(Y-ty)+(Z-tz)*(Z-tz))*h*lo;push(G+H,j);}}}
 int m=0;if(ok){for(int i=t;i>=0&&m<maxn;i=pr[i])out[m++]=i;}free(g);free(pr);return m;}
