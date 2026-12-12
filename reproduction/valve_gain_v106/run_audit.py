"""Reproduce H2A source intake and frozen positive-gain decision diagnostic."""
import argparse,csv,ctypes as C,hashlib,io,json,math,re,zipfile
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
from scipy.io import loadmat

SHA='5c86f86d73cda63b2adee65d9ed4a7a38a217bd3e7b372ae0c6a805718be3c47'
RAR_SHA='f96f6af50f99d23ce398c3862e8bb1399488be6e96418c6b1b5d35e44483191e'
V4_HASH={'ramps':'2026893d8c771e93cc0ef1381bedaadd063b828bfa20a52f3412c1e864ca1ec0','sinusoidal':'72e73d8adee8192399ae841c8ca2226a1d49b1a9ded38f69a5b1b0b14879ebdd'}
PROT={'ident_wn':48000,'ident_S':50001,'assinatura':59003,'teste_min_max':36001}
GAINS={'grafite':(Q('2.9'),Q('2.858')),'teflon':(Q('2.9'),Q('2.425'))}
MET=['R','T','E','AND']

def sha(x):return hashlib.sha256(x).hexdigest()
def fsha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def scalar(d,k):
    a=d.get(k)
    return float(a.ravel()[0]) if a is not None and a.size==1 else None

def read_mat(z,n):return loadmat(io.BytesIO(z.read(n)))
def channels(d,v):return tuple(np.asarray(d[k+'_'+v],dtype=np.float64).ravel() for k in ('IP','PT','LVDT'))
def exact_int(a):
    rat=[float(x).as_integer_ratio() for x in a];den=max(d for _,d in rat)
    assert all(den%d==0 for _,d in rat)
    y=[n*(den//d) for n,d in rat]
    assert all(Q(k,den)==Q(float(x)) for k,x in zip(y,a))
    return y,den

def metrics(y):
    lo=hi=y[0];rise=fall=travel=0;prev=y[0]
    for x in y[1:]:
        rise=max(rise,x-lo);fall=max(fall,hi-x);lo=min(lo,x);hi=max(hi,x)
        travel+=abs(x-prev);prev=x
    return hi-lo,travel,min(rise,fall)

def independent(y):
    if len(y)<3:return max(y)-min(y),sum(abs(a-b) for a,b in zip(y,y[1:])),0
    lo=[y[-1]]*len(y);hi=lo.copy()
    for i in range(len(y)-2,-1,-1):lo[i]=min(lo[i+1],y[i]);hi[i]=max(hi[i+1],y[i])
    p=q=y[0];e=0
    for j in range(1,len(y)-1):
        e=max(e,y[j]-max(p,lo[j+1]),min(q,hi[j+1])-y[j]);p=min(p,y[j]);q=max(q,y[j])
    return max(y)-min(y),sum(abs(a-b) for a,b in zip(y,y[1:])),e

def crit(m):r,t,e=m;return (r,t/4,2*e,min(r,t/4,2*e))
def write_csv(p,rows):
    if not rows: raise ValueError('empty output '+str(p))
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def rar_members(p):
    # libarchive read-only; never run executable contents, return exactly two named CSVs.
    lib=C.CDLL('libarchive.so'); ptr=C.c_void_p
    sig={'archive_read_new':([],ptr),'archive_read_support_filter_all':([ptr],C.c_int),'archive_read_support_format_all':([ptr],C.c_int),'archive_read_open_filename':([ptr,C.c_char_p,C.c_size_t],C.c_int),'archive_read_next_header':([ptr,C.POINTER(ptr)],C.c_int),'archive_entry_pathname':([ptr],C.c_char_p),'archive_read_data':([ptr,ptr,C.c_size_t],C.c_ssize_t),'archive_read_data_skip':([ptr],C.c_int),'archive_read_free':([ptr],C.c_int),'archive_error_string':([ptr],C.c_char_p)}
    for name,(args,ret) in sig.items():fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret
    a=lib.archive_read_new();assert a
    out={}
    try:
        lib.archive_read_support_filter_all(a);lib.archive_read_support_format_all(a)
        if lib.archive_read_open_filename(a,str(p).encode(),10240)!=0:raise RuntimeError(lib.archive_error_string(a))
        e=ptr();buf=C.create_string_buffer(65536)
        while True:
            rc=lib.archive_read_next_header(a,C.byref(e))
            if rc==1:break
            if rc!=0:raise RuntimeError(lib.archive_error_string(a))
            n=lib.archive_entry_pathname(e).decode('utf-8','replace');m=re.search(r'graphite_data_ol_(ramps|sinusoidal)\.csv$',n)
            if not m:lib.archive_read_data_skip(a);continue
            blocks=[]
            while True:
                l=lib.archive_read_data(a,buf,len(buf))
                if l==0:break
                if l<0:raise RuntimeError(lib.archive_error_string(a))
                blocks.append(buf.raw[:l])
            assert m.group(1) not in out;out[m.group(1)]=b''.join(blocks)
    finally:lib.archive_read_free(a)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--rar',type=Path);p.add_argument('--out',type=Path,required=True);args=p.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    assert args.source.stat().st_size==131323724 and fsha(args.source)==SHA
    z=zipfile.ZipFile(args.source);assert z.testzip() is None
    names=sorted(n for n in z.namelist() if re.fullmatch(r'Experimental Data/(MA|MF)/[^/]+\.mat',n));assert len(names)==22
    code=z.read('Experimental Data/MA/analyze_data.m').decode('latin1');init=z.read('Experimental Data/MA/init_data.m').decode('latin1');assert 'LVDT_grafite*29e-3/10' in code and 'LVDT_teflon*29e-3/10' in code and '% x_max = 24.25e-3;' in init and 'dt = 5e-3;' in init
    inv=[];data={};checks={'exact_binary64_coordinates':0,'independent_metric_paths':0,'predecessor_repeat_completions':0,'scale_ratio_checks':0,'paired_command_rows':0,'synthetic_metric_checks':0}
    for name in names:
        group=name.split('/')[1];v=name.split('/')[-1].split('_')[0];d=read_mat(z,name);ip,pt,x=channels(d,v)
        same=len(ip)==len(pt)==len(x);finite=all(np.isfinite(a).all() for a in (ip,pt,x));stored=d.get('x');err=None
        if stored is not None and stored.size==x.size and np.isfinite(stored).all():err=float(np.max(np.abs(stored.ravel()-x*29e-3/10)))
        inv.append(dict(member=name,sha256=sha(z.read(name)),bytes=z.getinfo(name).file_size,group=group,valve=v,rows=len(x),aligned=int(same),finite=int(finite),dt_nominal_s=scalar(d,'dt'),saved_x_max_abs_diff_vs_active_MA_gain_m=err if group=='MA' else '',saved_x_max_parameter_m=scalar(d,'x_max'),has_saved_x=int(stored is not None)))
        if group=='MA':data[name]=(ip,pt,x)
    assert sum(r['rows'] for r in inv)==2465319
    write_csv(out/'source_inventory.csv',inv)
    overlap=[];status='HOLD_NO_RAR'
    if args.rar:
        assert fsha(args.rar)==RAR_SHA
        try:raw=rar_members(args.rar)
        except Exception as e:raw={};status='HOLD_RAR_EXTRACTION_'+type(e).__name__
        if raw:
            assert set(raw)==set(V4_HASH)
            for key,stem in [('ramps','rampas'),('sinusoidal','vel_senoidal')]:
                b=raw[key];assert sha(b)==V4_HASH[key];a=np.loadtxt(io.BytesIO(b),delimiter=',');ip,pt,x=data[f'Experimental Data/MA/grafite_{stem}.mat'];assert a.shape==(len(x),3)
                errs=np.max(np.abs(a-np.column_stack((ip,pt*25000,x*28.58e-3/10))),axis=0);ok=bool(np.all(errs<=np.array([1e-8,1e-5,1e-10])))
                # G01 independently documents percentage OP = 10 * voltage-scaled IP.
                # Retain the original wrong-unit comparison, add corrected comparison only.
                err_op_corrected=float(np.max(np.abs(a[:,0]-10*ip)))
                corrected=bool(err_op_corrected<=1e-8 and errs[1]<=1e-5 and errs[2]<=1e-10)
                overlap.append(dict(v4=key,v1=stem,rows=len(x),v4_csv_sha256=sha(b),max_abs_OP_wrong_unit=float(errs[0]),max_abs_P_Pa=float(errs[1]),max_abs_x_m=float(errs[2]),original_wrong_unit_gate=int(ok),max_abs_OP_after_documented_10x=float(err_op_corrected),corrected_unit_gate=int(corrected)))
            status='PASS_DOCUMENTED_UNIT_CROSSWALK' if all(r['corrected_unit_gate'] for r in overlap) else 'HOLD_NUMERICAL_DISCREPANCY'
    if overlap:write_csv(out/'v1_v4_overlap.csv',overlap)
    rows=[];decisions=[];pair=[]
    for pr,n in PROT.items():
        g=data[f'Experimental Data/MA/grafite_{pr}.mat'];t=data[f'Experimental Data/MA/teflon_{pr}.mat'];assert len(g[0])==len(t[0])==n and np.array_equal(g[0],t[0]);checks['paired_command_rows']+=n
        pair.append(dict(protocol=pr,rows_per_valve=n,IP_exact_equal=1,IP_array_sha256=sha(np.asarray(g[0],dtype='<f8').tobytes())))
        for v,arr in [('grafite',g),('teflon',t)]:
            assert all(len(a)==n and np.isfinite(a).all() for a in arr)
            y,den=exact_int(arr[2]);checks['exact_binary64_coordinates']+=n
            full=metrics(y);assert full==independent(y);checks['independent_metric_paths']+=1
            assert all(k>0 for k in full)
            masks=[(0,0,0,0)]+[(f,pos,1+round(pos*(n-round(f*n)-2)),round(f*n)) for f in (.1,.3) for pos in (.15,.5,.85)]
            for f,pos,s,m in masks:
                if m:
                    assert s>0 and s+m<n
                    kept=y[:s]+y[s+m:];q=metrics(kept);assert q==independent(kept);checks['independent_metric_paths']+=1
                    completed=y[:s]+[y[s-1]]*m+y[s+m:];assert metrics(completed)==independent(completed)==q;checks['independent_metric_paths']+=1;checks['predecessor_repeat_completions']+=1
                else:q=full
                assert all(a<=b for a,b in zip(q,full));volts=tuple(Q(a,den) for a in q);fullv=tuple(Q(a,den) for a in full);gain0,gain1=GAINS[v]
                crit0=crit(tuple(a*gain0 for a in volts));crit1=crit(tuple(a*gain1 for a in volts));assert all(a>=b for a,b in zip(crit0,crit1))
                rat=tuple(Q(a,b) for a,b in zip(q,full));assert tuple((a*gain0)/(b*gain0) for a,b in zip(volts,fullv))==tuple((a*gain1)/(b*gain1) for a,b in zip(volts,fullv))==rat;checks['scale_ratio_checks']+=3
                row=dict(protocol=pr,valve=v,n=n,fraction=f,position=pos,start=s,length=m,retained=n-m,gain0_mm_per_V=str(gain0),gain1_mm_per_V=str(gain1))
                for k,a,b,r in zip(MET[:3],volts,fullv,rat):row.update({k+'_V_exact':str(a),k+'_full_V_exact':str(b),k+'_retention_pct':float(100*r)})
                for k,a,b in zip(MET,crit0,crit1):row.update({k+'_a_max_nominal_mm_exact':str(a),k+'_a_max_alt_mm_exact':str(b),k+'_sensitive_threshold_width_mm':float(a-b)})
                rows.append(row)
                for frac in (Q(1,10),Q(1,2),Q(9,10)):
                    a=29*frac
                    for k,c0,c1 in zip(MET,crit0,crit1):
                        d0=int(c0>=a);d1=int(c1>=a);assert d0>=d1
                        decisions.append(dict(protocol=pr,valve=v,fraction=f,position=pos,threshold_fraction=str(frac),a_mm=float(a),metric=k,nominal_positive=d0,alternative_positive=d1,both_positive=d0*d1,conversion_sensitive=d0-d1))
    # independent exhaustive small-sequence check of the excursion identity.
    import itertools
    for n in range(1,7):
        for seq in itertools.product(range(3),repeat=n):
            e=max([0]+[min(s*(seq[j]-seq[i]),s*(seq[j]-seq[k])) for i in range(n) for j in range(i+1,n) for k in range(j+1,n) for s in (-1,1)])
            assert metrics(seq)==independent(seq) and metrics(seq)[2]==e;checks['synthetic_metric_checks']+=1
    write_csv(out/'pair_registry.csv',pair);write_csv(out/'motion_metrics.csv',rows);write_csv(out/'threshold_decisions.csv',decisions)
    summaries=[]
    for v in GAINS:
        for f in (0,.1,.3):
            subset=[r for r in rows if r['valve']==v and r['fraction']==f]
            s=dict(valve=v,fraction=f,cases=len(subset))
            for k in MET[:3]:s[k+'_median_retention_pct']=float(np.median([r[k+'_retention_pct'] for r in subset]));s[k+'_min_retention_pct']=min(r[k+'_retention_pct'] for r in subset)
            dd=[r for r in decisions if r['valve']==v and r['fraction']==f]
            s['threshold_decisions']=len(dd);s['nominal_positive']=sum(r['nominal_positive'] for r in dd);s['alternative_positive']=sum(r['alternative_positive'] for r in dd);s['sensitive']=sum(r['conversion_sensitive'] for r in dd)
            for k in MET:s[k+'_sensitive']=sum(r['conversion_sensitive'] for r in dd if r['metric']==k)
            summaries.append(s)
    write_csv(out/'summary_by_valve.csv',summaries)
    qa=dict(archive_sha256=SHA,archive_crc='PASS',archive_members=len(z.infolist()),experimental_files=len(inv),total_channel_rows=sum(r['rows'] for r in inv),primary_records=8,full_controls=8,masked_records=48,threshold_decisions=len(decisions),overlap_status=status,checks=checks,ma_saved_x_max_diff_m=max(r['saved_x_max_abs_diff_vs_active_MA_gain_m'] for r in inv if r['group']=='MA' and r['saved_x_max_abs_diff_vs_active_MA_gain_m'] is not None),nominal_dt_values=sorted(set(r['dt_nominal_s'] for r in inv)),all_records_finite=all(r['finite'] for r in inv),all_record_channels_aligned=all(r['aligned'] for r in inv),scope='Recorded LVDT and two stipulated gains only; no physical calibration, force or work.')
    (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2));print((out/'summary_by_valve.csv').read_text());print('Sensitive cases:',sum(r['conversion_sensitive'] for r in decisions));print('Mask-sensitive:',sum(r['conversion_sensitive'] for r in decisions if r['fraction']));print('Conjunction-sensitive:',sum(r['conversion_sensitive'] for r in decisions if r['fraction'] and r['metric']=='AND'))
if __name__=='__main__':main()
