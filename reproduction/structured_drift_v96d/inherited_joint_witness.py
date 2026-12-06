"""Exact finite interval witnesses: range, total variation and ordered excursion."""
from itertools import product, combinations

def clip(x,l,u):return min(u,max(l,x))

def excursion(x):
    if len(x)<3:return 0
    return excursion_lower(x,x)

def excursion_lower(lo,hi):
    assert len(lo)==len(hi)>0
    # strict prefix/suffix extrema of opposite interval bounds
    n=len(lo)
    if n<3:return 0
    low_r=[hi[-1]]*n; high_r=[lo[-1]]*n
    for i in range(n-2,-1,-1):
        low_r[i]=min(hi[i],low_r[i+1]); high_r[i]=max(lo[i],high_r[i+1])
    lmin,hmax=hi[0],lo[0];e=0
    for j in range(1,n-1):
        e=max(e,lo[j]-max(lmin,low_r[j+1]),min(hmax,high_r[j+1])-hi[j]);lmin=min(lmin,hi[j]);hmax=max(hmax,lo[j])
    return e

def solve(lo,hi):
    assert len(lo)==len(hi)>0 and all(a<=b for a,b in zip(lo,hi))
    a,b=lo[0],hi[0];cost=0;states=[(a,b)]
    for l,u in zip(lo[1:],hi[1:]):
        if l>b:cost+=l-b;a=b=l
        elif u<a:cost+=a-u;a=b=u
        else:a,b=max(a,l),min(b,u)
        states.append((a,b))
    y=[a]
    for l,u in reversed(states[:-1]):y.append(clip(y[-1],l,u))
    y.reverse()
    E=excursion_lower(lo,hi)
    assert excursion(y)==E
    L,U=max(lo),min(hi);r=max(0,L-U);a,b=(U,L) if U<L else (L,L)
    y=[clip(t,a,b) for t in y]
    assert all(l<=x<=u for l,x,u in zip(lo,y,hi))
    assert max(y)-min(y)==r and sum(abs(u-v) for u,v in zip(y,y[1:]))==cost and excursion(y)==E
    return (r,cost,E),y

def direct(x):
    # Independent exact small-panel cubic objective calculation.
    e=max([0]+[max(min(x[j]-x[i],x[j]-x[k]),min(x[i]-x[j],x[k]-x[j])) for i,j,k in combinations(range(len(x)),3)])
    return max(x)-min(x),sum(abs(u-v) for u,v in zip(x,x[1:])),e

def exhaustive(lo,hi):
    objs=[direct(x) for x in product(*(range(l,u+1) for l,u in zip(lo,hi)))];m=tuple(map(min,zip(*objs)));assert m in objs
    return m,len(objs)
