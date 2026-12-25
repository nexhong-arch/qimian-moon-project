// 三维 FDTD，2.45 GHz。每格一个 eps/sigma；外圈渐变吸收层；源 = 沿 x 的一小段电流；一个盒子面上做单频傅里叶，给远场用
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <pthread.h>
#define NT 6
typedef struct{pthread_mutex_t m;pthread_cond_t c;int n,k,g;}Bar;
static void bi(Bar*b,int n){pthread_mutex_init(&b->m,0);pthread_cond_init(&b->c,0);b->n=n;b->k=0;b->g=0;}
static void bw(Bar*b){pthread_mutex_lock(&b->m);int g=b->g;if(++b->k==b->n){b->g++;b->k=0;pthread_cond_broadcast(&b->c);}else while(g==b->g)pthread_cond_wait(&b->c,&b->m);pthread_mutex_unlock(&b->m);}
static int nx,ny,nz,ST;static float*E[3],*H[3];static const float*Ca,*Cb,*Da,*Db;static Bar B;static double w0,dt_;static int sx,sy,sz,sl;static float*Dr;static int bx0,bx1,by0,by1,bz0,bz1;static double t0_,tw;static float inj;
#define ID(i,j,k) ((i)+nx*((j)+ny*(k)))
static void*run(void*a){int id=(int)(long)a;int k0=1+(nz-2)*id/NT,k1=1+(nz-2)*(id+1)/NT;int Y=nx,Z=nx*ny;
 for(int s=0;s<ST;s++){
  for(int k=k0;k<k1;k++)for(int j=1;j<ny-1;j++){int b=ID(0,j,k);float*ex=E[0]+b,*ey=E[1]+b,*ez=E[2]+b,*hx=H[0]+b,*hy=H[1]+b,*hz=H[2]+b;const float*da=Da+b,*db=Db+b;
   for(int i=1;i<nx-1;i++){hx[i]=da[i]*hx[i]+db[i]*((ey[i+Z]-ey[i])-(ez[i+Y]-ez[i]));hy[i]=da[i]*hy[i]+db[i]*((ez[i+1]-ez[i])-(ex[i+Z]-ex[i]));hz[i]=da[i]*hz[i]+db[i]*((ex[i+Y]-ex[i])-(ey[i+1]-ey[i]));}}
  bw(&B);
  for(int k=k0;k<k1;k++)for(int j=1;j<ny-1;j++){int b=ID(0,j,k);float*ex=E[0]+b,*ey=E[1]+b,*ez=E[2]+b,*hx=H[0]+b,*hy=H[1]+b,*hz=H[2]+b;const float*ca=Ca+b,*cb=Cb+b;
   for(int i=1;i<nx-1;i++){ex[i]=ca[i]*ex[i]+cb[i]*((hz[i]-hz[i-Y])-(hy[i]-hy[i-Z]));ey[i]=ca[i]*ey[i]+cb[i]*((hx[i]-hx[i-Z])-(hz[i]-hz[i-1]));ez[i]=ca[i]*ez[i]+cb[i]*((hy[i]-hy[i-1])-(hx[i]-hx[i-Y]));}}
  double t=(s+1)*dt_,g=exp(-(t-t0_)*(t-t0_)/(tw*tw))*sin(w0*(t-t0_));
  if(sz>=k0&&sz<k1){for(int i=0;i<sl;i++){int q=ID(sx+i,sy,sz);E[0][q]-=inj*Cb[q]*(float)(g*sin(M_PI*(i+.5)/sl));}}
  bw(&B);
  float c=(float)cos(w0*t),d=(float)-sin(w0*t);int M=bx1-bx0+1,N=by1-by0+1;                                             // 盒子内每格都累加（只取面，简单起见存 6 面）
  for(int k=k0;k<k1;k++){if(k<bz0||k>bz1)continue;for(int j=by0;j<=by1;j++){int f=(k==bz0||k==bz1||j==by0||j==by1);for(int i=bx0;i<=bx1;i+=(f||i==bx1)?1:(bx1-bx0)){size_t q=((size_t)(k-bz0)*N+(j-by0))*M+(i-bx0);int r=ID(i,j,k);float*o=Dr+q*12;
    float e0=.5f*(E[0][r]+E[0][r-1]),e1=.5f*(E[1][r]+E[1][r-Y]),e2=.5f*(E[2][r]+E[2][r-Z]);
    float h0=.25f*(H[0][r]+H[0][r-Y]+H[0][r-Z]+H[0][r-Y-Z]),h1=.25f*(H[1][r]+H[1][r-1]+H[1][r-Z]+H[1][r-1-Z]),h2=.25f*(H[2][r]+H[2][r-1]+H[2][r-Y]+H[2][r-1-Y]);
    o[0]+=e0*c;o[1]+=e0*d;o[2]+=e1*c;o[3]+=e1*d;o[4]+=e2*c;o[5]+=e2*d;o[6]+=h0*c;o[7]+=h0*d;o[8]+=h1*c;o[9]+=h1*d;o[10]+=h2*c;o[11]+=h2*d;}}}
  bw(&B);
 }return 0;}
double fdtd(int NX,int NY,int NZ,int steps,double dt,double f0,const float*ca,const float*cb,const float*da,const float*db,int s0,int s1,int s2,int slen,int*box,float*out,double*sv){
 nx=NX;ny=NY;nz=NZ;ST=steps;dt_=dt;w0=2*M_PI*f0;Ca=ca;Cb=cb;Da=da;Db=db;sx=s0;sy=s1;sz=s2;sl=slen;bx0=box[0];bx1=box[1];by0=box[2];by1=box[3];bz0=box[4];bz1=box[5];Dr=out;tw=2.2/f0;t0_=3.2*tw;inj=1;size_t n=(size_t)nx*ny*nz;for(int i=0;i<3;i++){E[i]=calloc(n,4);H[i]=calloc(n,4);}bi(&B,NT);pthread_t th[NT];for(long i=0;i<NT;i++)pthread_create(&th[i],0,run,(void*)i);for(int i=0;i<NT;i++)pthread_join(th[i],0);double e=0;for(size_t i=0;i<n;i++)for(int c=0;c<3;c++)e+=E[c][i]*E[c][i];double re=0,im=0;for(int s=0;s<steps;s++){double t=(s+1)*dt,g=exp(-(t-t0_)*(t-t0_)/(tw*tw))*sin(w0*(t-t0_));re+=g*cos(w0*t);im-=g*sin(w0*t);}sv[0]=re;sv[1]=im;for(int i=0;i<3;i++){free(E[i]);free(H[i]);}return e;}
