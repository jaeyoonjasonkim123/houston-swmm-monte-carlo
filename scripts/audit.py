"""Verify the paired run design and retained reports. No DLL needed. Optional archived workbook check."""
from engine import *
from pilot import design
from zipfile import ZipFile
def legacy(q):
 expected='bbabb3ad569104b3109c05d6e2ad970dfde05bc02421914f6424b17af9f65b7d'
 assert sha(q)==expected
 z=np.loadtxt(SRC/'archive_0.csv',delimiter=',',skiprows=1,usecols=(4,3))
 with ZipFile(q) as w:
  contents=w.read('xl/worksheets/sheet1.xml').decode()
  cells={k+v:float(x) for k,v,x in re.findall(r'<c r="([CD])(\d+)"[^>]*><v>([^<]+)</v>',contents)}
 rows=[]
 for a,b in [(6,7203),(7208,8207)]:
  y=np.array([[cells[k+str(i)] for k in ('C','D')] for i in range(a,b+1)])
  if a==6:
   assert np.max(abs(np.sort(y,axis=0)-np.sort(z,axis=0)))<1e-9
   assert np.allclose(np.sort(y.view([('x','<f8'),('y','<f8')]).ravel(),order=('x','y')).view('<f8'),np.sort(z.copy().view([('x','<f8'),('y','<f8')]).ravel(),order=('x','y')).view('<f8'),atol=1e-9)
  rows.append(dict(range='On Sag!C%d:D%d'%(a,b),count=len(y),negative_C=(y[:,0]<0).sum(),negative_D=(y[:,1]<0).sum(),workbook_sha256=expected))
 table(DEST/'legacy_counts.csv',rows)
def audit():
 for name,meta in json.loads((SRC/'sources.json').read_text()).items():
  assert sha(SRC/name)==meta['copy_sha256']
 pilots=list(csv.DictReader((DEST/'pilot.csv').open()))
 plans,inputs=design(len(pilots)//2)
 assert len(plans)==len(pilots)
 for row,plan in zip(pilots,plans):
  name,model,clog,options,keep=plan
  assert row['case']==name and json.loads(row['clog'])==clog
  assert row['inp_sha256']==hashlib.sha256(prep(model,clog,options).replace('\n','\r\n').encode('latin1')).hexdigest()
 rows=[]
 for label in ['checks','stability']:
  for r in csv.DictReader((DEST/(label+'.csv')).open()):
   folder=DEST/r['case']
   assert sha(folder/'model.inp')==r['inp_sha256']
   with (folder/'model.rpt').open(encoding='latin1') as f:txt=f.read(120000)
   for k,v in report(txt).items():assert str(v)==r[k]
   match=re.search(r'Highest Continuity Errors\s+\*+\s+Node (\w+) \(([-\d.]+)%\)',txt)
   rows.append(dict(case=r['case'],largest_reported_node=match.group(1) if match else '',node_error_pct=match.group(2) if match else '',flood_fraction_pct=round(100*float(r['flood_loss_acft'])/float(r['inflow_acft']),5)))
 table(DEST/'local_errors.csv',rows)
 print('Verified inputs, deterministic reports, and SHA-256 of all reconstructed Monte Carlo inputs.')
if __name__=='__main__':
 if len(sys.argv)>1:legacy(Path(sys.argv[1]))
 audit()

