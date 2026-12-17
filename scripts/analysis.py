"""Independent checks of the archive, topology, reruns and uncertainty experiment."""
from engine import *
from collections import defaultdict, Counter
import zipfile
def data(path):
 with path.open() as f:
  c=csv.reader(f);h=next(c)
  assert h[1:]==KEYS
  a=np.array(list(c))
 return a[:,0].astype('datetime64[m]').astype('int64'),a[:,1:].astype('float64')
def sections(model):
 d=defaultdict(list);k=''
 for line in (SRC/(model+'.inp')).read_text('latin1').splitlines():
  s=line.partition(';')[0].strip()
  if s.startswith('['):k=s.strip('[]').upper()
  elif s:d[k].append(s.split())
 return d
def topology():
 rows=[];outlets=[]
 for model in ['3','3a','3a_sep','3a_sep_alt']:
  z=sections(model)
  vals={r[0]:float(r[1]) for k in ('JUNCTIONS','OUTFALLS') for r in z[k]}
  out={r[0] for r in z['OUTFALLS']}
  outlets.extend([dict(model=model,link=a,upstream=u,outfall=v,length_ft=l,upstream_invert_ft=vals[u],outfall_invert_ft=vals[v],inlet_offset_ft=lo,outlet_offset_ft=hi) for a,u,v,l,n,lo,hi,*_ in z['CONDUITS'] if v in out])
  inlets=z['INLET_USAGE']
  info=dict(z['OPTIONS'])
  rows.append(dict(model=model,subcatchments=len(z['SUBCATCHMENTS']),acres=round(sum(float(l[3]) for l in z['SUBCATCHMENTS']),4),nodes=len(vals),links=len(z['CONDUITS']),street_links=sum(x[1]=='STREET' for x in z['XSECTIONS']),outfalls=len(out),inlet_assignments=len(inlets),inlet_units=sum(int(r[3]) for r in inlets),receiving_nodes=len(set(a[2] for a in inlets)),nonzero_clog=' '.join(a[0]+'='+a[4] for a in inlets if float(a[4])),start=info['START_DATE'],end=info['END_DATE'],rain=' '.join(z['RAINGAGES'][0]),ponding=info['ALLOW_PONDING'],pollutants=len(z['POLLUTANTS'])))
 table(DEST/'topology.csv',rows);table(DEST/'outlets.csv',outlets)
 a,b=sections('3'),sections('3a_sep')
 assert a['POLYGONS']==b['POLYGONS'] and a['JUNCTIONS']==b['JUNCTIONS']
def compare():
 rows=[];metrics=[];base=None
 for i in (0,50,80):
  t,z=data(SRC/('archive_%s.csv'%i))
  if base is None:base=z.copy()
  assert len(t)==7198 and np.all(np.diff(t)==1) and np.array_equal(z[:,:2],base[:,:2])
  for tag,y in [('archive',z),('all',None),('qa_05',None),('qa_02.5',None)]:
   if tag!='archive':
    tk,y=data(DEST/(tag+'_'+str(i))/'series.csv')
    assert np.array_equal(t,tk)
   s=summary(t,y)
   assert s['peak_records']==361
   s.update(source=tag,clog_pct=i)
   rows.append(s)
   for j,k in enumerate(KEYS):
    e=y[:,j]-z[:,j]
    if k in ('rain_in_h','runoff'):assert np.all(e==0)
    metrics.append(dict(source=tag,clog_pct=i,series=k,peak_archive=summary(t,z)[k+'_max'],peak=s[k+'_max'],peak_error_pct=100*(s[k+'_max']/summary(t,z)[k+'_max']-1),full_rmse=np.sqrt(np.mean(e**2)),full_max_abs_error=np.abs(e).max(),full_records=len(t),exact_samples=int(sum(e==0))))
 for r in rows:
  b=next(a for a in rows if a['source']==r['source'] and not a['clog_pct'])
  for k in ('ST4','outflow'):r[k+'_change_pct']=100*(r[k+'_max']/b[k+'_max']-1)
 table(DEST/'peak_comparison.csv',rows);table(DEST/'agreement.csv',metrics)
 print('Largest archive peak difference, %:',max(abs(r['peak_error_pct']) for r in metrics if r['source']=='all' and r['series'] in ('ST4','outflow')))
def pilot():
 with (DEST/'pilot.csv').open() as f:rows=list(csv.DictReader(f))
 with (DEST/'inputs.csv').open() as f:inputs={r['case']:r for r in csv.DictReader(f)}
 assert len(rows)==len(inputs)==len({r['inp_sha256'] for r in rows})
 reference=data(SRC/'archive_0.csv')[1][2879:3240,:2]
 with zipfile.ZipFile(DEST/'events_csv.zip') as z:
  assert len(z.namelist())==len(rows) and z.testzip() is None
  for r in rows:
   assert int(r['peak_records'])==361 and int(r['records'])==7198
   inp=inputs[r['case']]
   assert json.loads(r['clog'])=={k:float(val) for k,val in inp.items() if k!='case'}
   event=np.loadtxt(z.open(r['case']+'.csv'),skiprows=1,delimiter=',',usecols=range(1,7),dtype='float32')
   assert np.all(event[:,:2]==reference)
   for j,key in enumerate(KEYS):assert abs(event[:,j].max()-float(r[key+'_max']))<1e-6
 results=[]
 for group in ('shared','independent'):
  group_rows=[r for r in rows if r['case'].startswith(group)]
  print(group,len(group_rows))
  for key in ['ST4_max','outflow_max','external_acft','flood_loss_acft','runoff_err_pct','routing_err_pct','nonconverged_pct','seconds']:
   a=np.array([float(r[key]) for r in group_rows])
   vals=np.quantile(a,[0,.05,.5,.95,1],method='linear')
   results.append(dict(design=group,variable=key,n=len(a),minimum=vals[0],p05=vals[1],p50=vals[2],p95=vals[3],maximum=vals[4],mean=a.mean(),sd=a.std(ddof=1)))
   print(key,np.round(vals,5))
 print('Warnings:',Counter(r['warning_codes'] for r in rows))
 table(DEST/'quantiles.csv',results)
 # Paired resampling preserves the random number shared by the two designs.
 n=len(rows)//2;idx=np.random.default_rng(27201).integers(0,n,(5000,n));bs=[]
 for key in ('ST4_max','outflow_max'):
  vals=np.asarray([float(r[key]) for r in rows]).reshape(n,2)
  for prob in (.5,.95):
   diffs=np.quantile(vals[idx],prob,axis=1)
   a=np.quantile(vals,prob,axis=0)
   lo,hi=np.quantile(diffs[:,0]-diffs[:,1],[.025,.975])
   bs.append(dict(variable=key,quantile=prob,shared_minus_independent=a[0]-a[1],bootstrap_lo=lo,bootstrap_hi=hi,n_pairs=n,draws=5000,seed=27201))
 table(DEST/'sampling_error.csv',bs)
if __name__=='__main__':
 topology();compare()
 if (DEST/'pilot.csv').exists():pilot()

