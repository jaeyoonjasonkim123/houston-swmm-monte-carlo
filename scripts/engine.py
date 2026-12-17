"""Run EPA SWMM 5.2 shared solver library in isolated processes. No installed GUI required."""
import os,sys,ctypes,struct,re,hashlib,shutil,csv,time,tempfile,json
from pathlib import Path
import concurrent.futures as futures
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'source'
DEST=ROOT/'output'
KEYS=['rain_in_h','runoff','ST4','SEM5_lateral','outflow','flooding']
A=int(np.datetime64('2019-09-18T00:00','m').astype(int))
B=A+360
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prep(model,clog=None,options=None):
 sec='';lines=[]
 for l in (SRC/(model+'.inp')).read_text(encoding='latin1').splitlines():
  v=l.partition(';')[0].split()
  if v:
   if v[0].startswith('['):sec=v[0].strip('[]').upper()
   elif sec=='OPTIONS' and v[0] in (options or {}):l=v[0].ljust(24)+str(options[v[0]])
   elif sec=='INLET_USAGE' and clog is not None:
    v[4]=str(clog.get(v[0],clog.get('*',0)))
    l='   '.join(v)
  lines.append(l)
 return '\n'.join(lines)+'\n'
def run(dll):
 lib=ctypes.CDLL(str(dll))
 ver=lib.swmm_getVersion()
 if not (52000<=ver<53000):raise ValueError(ver)
 err=lib.swmm_open(b'model.inp',b'model.rpt',b'model.out')
 try:
  if not err:
   err=lib.swmm_start(1)
   if not err:
    elapsed=ctypes.c_double()
    while True:
     err=lib.swmm_step(ctypes.byref(elapsed))
     if err or elapsed.value<=0:break
    err=lib.swmm_end() or err
    if not err:err=lib.swmm_report()
 finally:lib.swmm_close()
 if err:raise RuntimeError(f'SWMM {err}: '+Path('model.rpt').read_text('latin1')[-850:])
 return ver
def outputs(path):
 x=path.read_bytes()
 magic,version,units,ns,nn,nl,npoll=struct.unpack_from('<7i',x)
 k,_,start,n,err,end=struct.unpack_from('<6i',x,len(x)-24)
 assert magic==end==516114522 and not (err or units or npoll) and n>0
 names=[]
 for _ in range(ns+nn+nl):
  a=struct.unpack_from('<i',x,k)[0];k+=4;names.append(x[k:k+a].decode());k+=a
 stride=2+8*ns+6*nn+5*nl+15
 assert len(x)-24-start==n*stride*4
 y=np.frombuffer(x,offset=start,count=n*stride,dtype='<f4').reshape(n,stride)
 t=np.rint(y[:,:2].copy().view('<f8').ravel()*1440).astype('int64')+int(np.datetime64('1899-12-30','m').astype(int))
 w=2+8*ns+6*nn+5*(names.index('ST4')-ns-nn); a=2+8*ns+6*(names.index('SEM5')-ns)+3
 z=y[:,[-14,-11,w,a,-4,-5]].astype('float64')
 assert np.isfinite(z).all()
 return t,z
def summary(t,z,full=False):
 mask=(t>=A)&(t<=B)
 if full or not mask.any():mask=np.ones(len(t),dtype=bool)
 ix=np.where(mask)[0]
 r={'records':len(t),'peak_records':len(ix)}
 for k,name in enumerate(KEYS):
  j=ix[z[ix,k].argmax()];r[name+'_max']=z[j,k];r[name+'_at']=str(np.datetime64(int(t[j]),'m'))
 return r
def report(txt):
 errors=re.findall(r'Continuity Error \(%\) *\.+\s+([-\d.]+)',txt)
 def number(s):return float(re.search(s+r'\s+([-\d.]+)',txt).group(1))
 return dict(runoff_err_pct=float(errors[0]),routing_err_pct=float(errors[1]),nonconverged_pct=number('Steps Not Converging *:'),external_acft=number(r'External Outflow *\.+'),flood_loss_acft=number(r'Flooding Loss *\.+'),inflow_acft=number(r'Wet Weather Inflow *\.+'),warnings=txt.count('WARNING '),warning_codes='|'.join(re.findall('WARNING (\\d+)',txt)))
def compact_report(source,target):
 # The full SWMM report repeats every link/node for every minute. Preserve the complete
 # diagnostics and all network summaries. The selected time series are distributed as CSV.
 with source.open('rb') as f:
  head=f.read(160000)
  match=re.search(rb'(?m)^ +\*+\s*\r?\n +(?:Subcatchment|Node|Link) Time Series Results',head)
  if match:
   f.seek(-500,2)
   tail=f.read().split(b'Analysis begun on:')
   content=head[:match.start()]+b'\r\n  [Extract: per-object time series omitted. See series.csv.]\r\n'
   if len(tail)>1:content+=b'  Analysis begun on:'+tail[-1]
  else:
   assert source.stat().st_size<=len(head)
   content=head
 target.write_bytes(content)
def job(j):
 name,model,clog,opt,keep,dll=j;dest=DEST/name
 t0=time.perf_counter();old=os.getcwd()
 with tempfile.TemporaryDirectory(prefix='swmm_') as td:
  os.chdir(td)
  try:
   c=prep(model,clog,opt)
   Path('model.inp').write_bytes(c.replace('\n','\r\n').encode('latin1'))
   shutil.copyfile(SRC/'Gage1.dat','Gage1.dat')
   ver=run(dll)
   with Path('model.rpt').open(encoding='latin1') as rf:
    txt=rf.read(160000)
   t,z=outputs(Path('model.out'))
   row=dict(case=name,model=model,version=ver,clog=json.dumps(clog,separators=(',',':')),options=json.dumps(opt,separators=(',',':')),inp_sha256=sha(Path('model.inp')),**summary(t,z),**report(txt),seconds=round(time.perf_counter()-t0,3))
   if keep:
    dest.mkdir(exist_ok=True,parents=True)
    for fn in ['model.inp','Gage1.dat']:shutil.copyfile(fn,dest/fn)
    compact_report(Path('model.rpt'),dest/'model.rpt')
    with (dest/'series.csv').open('w',newline='') as fp:
     w=csv.writer(fp,lineterminator='\n');w.writerow(['time']+KEYS);w.writerows(zip(t.astype('datetime64[m]').astype(str),*z.T))
   if not keep:
    mask=(t>=A)&(t<=B)
    assert mask.sum()==361 and t[0]==A-2879 and t[-1]==A+4318
    (DEST/'events').mkdir(exist_ok=True,parents=True)
    np.save(DEST/'events'/(name+'.npy'),z[mask].astype('<f4'))
   return row
  finally:os.chdir(old)
def table(path,rows):
 with path.open('w',newline='') as fp:
  wr=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
def batch(jobs,dll,label,workers=10):
 DEST.mkdir(parents=True,exist_ok=True)
 jobs=[(*j,str(Path(dll).resolve())) for j in jobs]
 with futures.ProcessPoolExecutor(max_workers=min(workers,len(jobs))) as pool:
  rows=[]
  for r in pool.map(job,jobs):
   rows.append(r)
   if len(jobs)<40 or len(rows)%10==0:print(r['case'],*(round(r[k],4) for k in ['ST4_max','outflow_max','runoff_err_pct','routing_err_pct','nonconverged_pct','seconds']),flush=True)
 table(DEST/(label+'.csv'),rows)
 return rows

