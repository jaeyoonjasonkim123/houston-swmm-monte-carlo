"""Verify the archived and newly simulated outputs without executing SWMM."""
from pathlib import Path
from zipfile import ZipFile
import csv, io, sys, hashlib, json
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
from pilot import design
from engine import prep
def rows(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))
def close(a,b):
    return np.isclose(float(a),float(b),rtol=2e-6,atol=1e-7)
out=ROOT/'output'; source=ROOT/'source'
for name,meta in json.loads((source/'sources.json').read_text()).items():
    assert hashlib.sha256((source/name).read_bytes()).hexdigest()==meta['copy_sha256'], name
pilot=rows(out/'pilot.csv'); inputs=rows(out/'inputs.csv')
assert len(pilot)==len(inputs)==256
plans,planned_inputs=design(128)
assert len(plans)==256
with ZipFile(out/'events_csv.zip') as z:
    assert set(z.namelist())=={r['case']+'.csv' for r in pilot}
    assert z.testzip() is None
    for r,i,pi,plan in zip(pilot,inputs,planned_inputs,plans):
        name,model,clog,options,keep=plan
        assert r['case']==i['case']==pi['case']==name and json.loads(r['clog'])==clog
        assert all(float(i[k])==float(v) for k,v in pi.items() if k!='case')
        assert hashlib.sha256(prep(model,clog,options).replace('\n','\r\n').encode('latin1')).hexdigest()==r['inp_sha256']
        event=list(csv.DictReader(io.StringIO(z.read(name+'.csv').decode())))
        assert len(event)==361 and event[0]['time']=='2019-09-18T00:00' and event[-1]['time']=='2019-09-18T06:00'
        for k in ['ST4','outflow','rain_in_h','runoff','SEM5_lateral','flooding']:
            assert close(max(float(e[k]) for e in event),r[k+'_max']), (name,k)
for group in ['shared','independent']:
    for key in ['ST4_max','outflow_max']:
        a=np.array([float(r[key]) for r in pilot if r['case'].startswith(group)])
        q=[r for r in rows(out/'quantiles.csv') if r['design']==group and r['variable']==key][0]
        assert len(a)==int(q['n'])==128
        assert close(np.median(a),q['p50']) and close(np.quantile(a,.95),q['p95'])
        print(f'{group}: {key} median={float(q["p50"]):.6f}, p95={float(q["p95"]):.6f}')
mx=0
for i in [0,50,80]:
    saved=[r for r in rows(source/f'archive_{i}.csv') if '2019-09-18T00:00'<=r['time'].replace(' ','T')[:16]<='2019-09-18T06:00']
    rerun=[r for r in rows(out/f'all_{i}'/'series.csv') if '2019-09-18T00:00'<=r['time'].replace(' ','T')[:16]<='2019-09-18T06:00']
    assert len(saved)==len(rerun)==361
    for k in ['ST4','outflow']:
        a=max(float(r[k]) for r in saved); b=max(float(r[k]) for r in rerun)
        mx=max(mx,100*abs(b/a-1))
assert mx<.24
print(f'Archived six-peak reconstruction maximum relative error: {mx:.6f}%')
print('PASS: source hashes, 256 input designs, 256 event series, peak reconstruction and quantiles.')
