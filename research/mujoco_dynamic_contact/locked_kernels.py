def exact_range(z,r,d):
    # Prefix extrema of z_i +/- accumulated budget.
    s=0; R=0; up=-z[0]-r[0]; down=z[0]-r[0]
    for j in range(1,len(z)):
        s+=d[j-1]
        R=max(R,z[j]-s-r[j]+up,-z[j]-s-r[j]+down)
        up=max(up,-z[j]+s-r[j]);down=max(down,z[j]+s-r[j])
    return R

def exact_tv(z,r,d):
    states=(-1,0,1); D={0:0}
    for i,di in enumerate(d):
        delta=z[i+1]-z[i]
        D={p:p*delta-di*abs(p)+max(v-r[i]*abs(p-q) for q,v in D.items()) for p in states}
    return max(v-r[-1]*abs(p) for p,v in D.items())

def draw(x):
    lo=hi=x[0];u=d=0
    for v in x[1:]:u=max(u,v-lo);d=max(d,hi-v);lo=min(lo,v);hi=max(hi,v)
    return u,d

def metrics(x):
    u,d=draw(x);return dict(R=max(u,d),T=sum(abs(a-b) for a,b in zip(x,x[1:])),E=min(u,d),U=u,D=d)

def directional(z,r,d):
    s=0;u=v=0;up=-z[0]-r[0];down=z[0]-r[0]
    for j in range(1,len(z)):
        s+=d[j-1];u=max(u,z[j]-s-r[j]+up);v=max(v,-z[j]-s-r[j]+down);up=max(up,-z[j]+s-r[j]);down=max(down,z[j]+s-r[j])
    return u,v

def down_witness(z,r,d,h):
    b=[0]
    for v in d:b.append(b[-1]-v)
    lo=[a-bi-ri for a,bi,ri in zip(z,b,r)];hi=[a-bi+ri for a,bi,ri in zip(z,b,r)]
    x=[];p=lo[0]
    for l,u in zip(lo,hi):
        xx=max(l,p-h);assert xx<=u;x.append(xx);p=max(p,l)
    assert draw(x)[1]==h and all(abs(a-bi-xi)<=ri for a,bi,xi,ri in zip(z,b,x,r))
    assert all(abs(a-bb)<=di for a,bb,di in zip(b,b[1:],d))
    return x,b

def minima(z,r,d):
    u,v=directional(z,r,d);R=exact_range(z,r,d);T=exact_tv(z,r,d);assert R==max(u,v)
    x,b=down_witness(z,r,d,v);xx,bb=down_witness([-a for a in z],r,d,u)
    assert min(metrics(x)['E'],metrics([-a for a in xx])['E'])==min(u,v)
    return dict(R=R,T=T,E=min(u,v),U=u,D=v)
