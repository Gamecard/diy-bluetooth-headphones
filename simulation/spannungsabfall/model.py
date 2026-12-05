# SPDX-License-Identifier: GPL-3.0-or-later
import numpy as np, pickle, math
from PIL import Image, ImageDraw
RHO=1.72e-8
TCU=[35e-6,35e-6]   # JLC 2 Lagen: 1 oz aussen (ANNAHME 35 um, Bahn-Endstaerke eher ~30 um)
LN=['F.Cu','B.Cu']
H=0.4; RES=0.1; K=int(round(H/RES))
X0=48.0;Y0=8.5;NX=int(104.0/H);NY=int(121.0/H)   # Platinenumriss 48,5..151,4 x 9..128,9 (extract.py)
# via barrel
def via_r(drill,L):
    dm=drill+18e-3
    return RHO*L*1e-3/(math.pi*dm*1e-3*18e-6)
VL=[1.6]  # mm Hülse F.Cu-B.Cu
D=None
def load(B):
    global D
    D=pickle.load(open(f'data_{B}.pkl','rb'))

def raster(polys):
    W=NX*K;Hh=NY*K
    acc=np.zeros((Hh,W),np.uint8)
    for out,holes in polys:
        im=Image.new('L',(W,Hh),0);d=ImageDraw.Draw(im)
        d.polygon([((x-X0)/RES,(y-Y0)/RES) for x,y in out],fill=255)
        for h in holes: d.polygon([((x-X0)/RES,(y-Y0)/RES) for x,y in h],fill=0)
        acc=np.maximum(acc,np.array(im))
    f=acc.reshape(NY,K,NX,K).mean(axis=(1,3))/255.0
    return f

class UF:
    def __init__(s,n): s.p=np.arange(n)
    def find(s,a):
        p=s.p
        r=a
        while p[r]!=r:r=p[r]
        while p[a]!=r:p[a],a=r,p[a]
        return r
    def union(s,a,b):
        a=s.find(a);b=s.find(b)
        if a!=b:s.p[max(a,b)]=min(a,b)

class Net:
    def __init__(s,name):
        s.name=name;d=D[name];s.d=d
        s.F={}  # layer -> fraction array
        for L,polys,_ in d['zones']:
            f=raster(polys); s.F[L]=np.maximum(s.F[L],f) if L in s.F else f
        s.cellid={}
        n=0
        for L,f in s.F.items():
            m=f>0.1
            ids=-np.ones(f.shape,np.int64); ids[m]=np.arange(n,n+m.sum()); n+=int(m.sum())
            s.cellid[L]=ids
        s.n=n
        s.ties=[];s.E=[]  # E: (a,b,g)
        s.keys={}
        s.cell_edges=[]
        for L,f in s.F.items():
            ids=s.cellid[L];Rs=RHO/TCU[L]
            a=ids[:,:-1];b=ids[:,1:];m=(a>=0)&(b>=0)
            g=np.minimum(f[:,:-1],f[:,1:])[m]/Rs
            s.E.append((a[m],b[m],g,L,0))
            a=ids[:-1,:];b=ids[1:,:];m=(a>=0)&(b>=0)
            g=np.minimum(f[:-1,:],f[1:,:])[m]/Rs
            s.E.append((a[m],b[m],g,L,1))
        s.extra=[]  # (a,b,g,kind,info)
        s.tracknodes={}  # layer -> list of (node,x,y)
        s.build()
    def newnode(s):
        s.n+=1;return s.n-1
    def key(s,L,x,y):
        k=(L,round(x/0.005),round(y/0.005))
        if k not in s.keys: s.keys[k]=s.newnode(); s.tracknodes.setdefault(L,[]).append((s.keys[k],x,y))
        return s.keys[k]
    def cell_at(s,L,x,y):
        if L not in s.cellid:return -1,0
        i=int((x-X0)/H);j=int((y-Y0)/H)
        if 0<=i<NX and 0<=j<NY: return s.cellid[L][j,i],s.F[L][j,i]
        return -1,0
    def cells_in(s,L,x0,y0,x1,y1,thr):
        if L not in s.cellid:return []
        i0=max(0,int((x0-X0)/H));i1=min(NX-1,int((x1-X0)/H));j0=max(0,int((y0-Y0)/H));j1=min(NY-1,int((y1-Y0)/H))
        sub=s.cellid[L][j0:j1+1,i0:i1+1];f=s.F[L][j0:j1+1,i0:i1+1]
        return [int(v) for v in sub[(sub>=0)&(f>thr)]]
    def build(s):
        d=s.d
        # tracks
        s.tr=[]  # (a,b,R,trackindex)
        for ti,(L,x1,y1,x2,y2,w) in enumerate(d['tracks']):
            ln=math.hypot(x2-x1,y2-y1);ns=max(1,int(math.ceil(ln/0.5)))
            prev=s.key(L,x1,y1)
            for k in range(1,ns+1):
                x=x1+(x2-x1)*k/ns;y=y1+(y2-y1)*k/ns
                cur=s.key(L,x,y)
                R=RHO*(ln/ns*1e-3)/(w*1e-3*TCU[L])
                s.tr.append((prev,cur,R,ti))
                prev=cur
        # zone ties for track nodes
        for L,lst in s.tracknodes.items():
            for nd,x,y in lst:
                c,f=s.cell_at(L,x,y)
                if c>=0 and f>=0.5: s.ties.append((nd,c))
                elif c>=0: s.extra.append((nd,c,1/(RHO/TCU[L]),'x',None))
        # vias
        s.vianodes=[]
        for vi,(x,y,dr,dia) in enumerate(d['vias']):
            nds=[]
            for L in range(2):
                nd=s.key(L,x,y);nds.append(nd)
                r=0.25
                for c in s.cells_in(L,x-r,y-r,x+r,y+r,0.1): s.ties.append((nd,c))
                # proximity to track nodes of other keys
                for (n2,xx,yy) in s.tracknodes.get(L,[]):
                    if n2!=nd and (xx-x)**2+(yy-y)**2<0.2**2: s.ties.append((nd,n2))
            for L in range(1):
                s.extra.append((nds[L],nds[L+1],1/via_r(dr,VL[L]),'via',vi))
            s.vianodes.append(nds)
        # pads
        s.padnodes={}
        for pi,p in enumerate(d['pads']):
            x0,y0,x1,y1=p['bb'];nds=[]
            for L in p['layers']:
                nd=s.newnode();nds.append(nd)
                for c in s.cells_in(L,x0-0.4,y0-0.4,x1+0.4,y1+0.4,0.1): s.ties.append((nd,c))
                for (n2,xx,yy) in s.tracknodes.get(L,[]):
                    if x0-0.05<=xx<=x1+0.05 and y0-0.05<=yy<=y1+0.05: s.ties.append((nd,n2))
                for vi,(vx,vy,_,_) in enumerate(d['vias']):
                    if x0<=vx<=x1 and y0<=vy<=y1: s.ties.append((nd,s.vianodes[vi][L]))
            for a in nds[1:]: s.extra.append((nds[0],a,1000.,'padbarrel',None))
            s.padnodes[(p['ref'],p['num'])]=nds
    def solve(s,inj,tol=1e-9,maxit=30000):
        N=s.n;uf=UF(N)
        for a,b in s.ties: uf.union(a,b)
        root=np.array([uf.find(i) for i in range(N)]);u,inv=np.unique(root,return_inverse=True);M=len(u)
        s.inv=inv;s.M=M
        A=[];B=[];G=[];S=[]  # source tag
        for a,b,g,L,dr in s.E:
            A.append(inv[a]);B.append(inv[b]);G.append(g)
        A=np.concatenate(A) if A else np.zeros(0,int);B=np.concatenate(B) if B else np.zeros(0,int);G=np.concatenate(G) if G else np.zeros(0)
        ex=[];
        for a,b,R,ti in s.tr: ex.append((inv[a],inv[b],1/R))
        for a,b,g,k,i in s.extra: ex.append((inv[a],inv[b],g))
        ex=np.array(ex);
        A=np.concatenate([A,ex[:,0].astype(int)]);B=np.concatenate([B,ex[:,1].astype(int)]);G=np.concatenate([G,ex[:,2]])
        m=A!=B;A=A[m];B=B[m];G=G[m]
        s.A,s.B,s.G=A,B,G
        # components
        uf2=UF(M)
        for a,b in zip(A,B): uf2.union(a,b)
        comp=np.array([uf2.find(i) for i in range(M)]);s.comp=comp
        b=np.zeros(M)
        for nodes,I in inj:
            ids=sorted(set(int(inv[n]) for n in nodes))
            for i in ids:b[i]+=I/len(ids)
        # check balance per component
        s.bal={}
        for c in np.unique(comp[b!=0]):
            s.bal[int(c)]=b[comp==c].sum()
        deg=np.bincount(A,G,M)+np.bincount(B,G,M)
        def mv(x):
            return deg*x-np.bincount(A,G*x[B],M)-np.bincount(B,G*x[A],M)
        # project b per component to zero-sum (disconnected leftovers)
        for c,v in s.bal.items():
            if abs(v)>1e-9:
                mk=comp==c;cnt=mk.sum();b[mk]-=v/cnt
        dg=np.where(deg>0,deg,1.0)
        x=np.zeros(M);r=b.copy();z=r/dg;p=z.copy();rz=r@z;bn=np.linalg.norm(b)
        for it in range(maxit):
            Ap=mv(p);al=rz/(p@Ap);x+=al*p;r-=al*Ap
            if np.linalg.norm(r)<tol*bn: break
            z=r/dg;rz2=r@z;p=z+rz2/rz*p;rz=rz2
        s.it=it;s.res=np.linalg.norm(r)/bn if bn>0 else 0
        # per-component mean removal not needed; potential relative
        s.x=x
        return x
    def V(s,node): return s.x[s.inv[node]]
