"""Two illustrative dependency assumptions with the same marginal U(0,80) for each assignment."""
from stability import opts
from engine import *
SEED=20261216
def design(n):
 section=(SRC/'3a_sep.inp').read_text('latin1').split('[INLET_USAGE]')[1].split('[')[0]
 ids=[l.split()[0] for l in section.splitlines() if l.strip() and not l.strip().startswith(';')]
 assert len(set(ids))==len(ids)==31
 rng=np.random.Generator(np.random.PCG64(SEED))
 cases=[];inputs=[]
 for i in range(n):
  vals=rng.uniform(0,80,31).round(5).tolist()
  for typ,vec in [('shared',[vals[0]]*31),('independent',vals)]:
   key='%s_%03d'%(typ,i+1);clog=dict(zip(ids,vec))
   inputs.append(dict(case=key,**clog))
   cases.append((key,'3a_sep',clog,opts('05'),False))
 return cases,inputs
def main(dll,n,workers):
 # Preflight numerical checks on the three controlled cases. Not validation of the site boundary.
 with (DEST/'stability.csv').open() as f:qa={r['case']:r for r in csv.DictReader(f)}
 for i in (0,50,80):
  a,b=[qa['qa_'+st+'_'+str(i)] for st in ('05','02.5')]
  for r in (a,b):
   assert all(abs(float(r[k]))<1 for k in ['runoff_err_pct','routing_err_pct','nonconverged_pct'])
  for k in ('ST4_max','outflow_max','external_acft','flood_loss_acft'):
   assert abs(float(a[k])/float(b[k])-1)<.05
 jobs,inputs=design(n)
 table(DEST/'inputs.csv',inputs)
 rows=batch(jobs,dll,'pilot',workers)
 import zipfile,io
 with zipfile.ZipFile(DEST/'events_csv.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for r in rows:
   name=r['case'];fn=DEST/'events'/(name+'.npy')
   a=np.load(fn)
   buff=io.StringIO();w=csv.writer(buff,lineterminator='\n')
   w.writerow(['time']+KEYS)
   w.writerows(zip(np.arange(A,B+1).astype('datetime64[m]').astype(str),*a.T))
   z.writestr(name+'.csv',buff.getvalue());fn.unlink()
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 128,int(sys.argv[3]) if len(sys.argv)>3 else 12)

