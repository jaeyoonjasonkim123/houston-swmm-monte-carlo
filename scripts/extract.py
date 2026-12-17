"""Optional: re-extract the bundled columns and source models from Materials."""
from pathlib import Path
import hashlib, csv, sys, json, re
SRC=Path(__file__).resolve().parents[1]/'source'
def main(m):
 f=m/'Final_SWMM'
 d=f/'0,50,80% SWMM result'/'050323'; s=d/'SWMM'
 files={'3.inp':s/'3_Updated_Magnolia Park_SWMM.inp','3a.inp':s/'3a_Updated_Magnolia Park_SWMM.inp','3a_sep.inp':s/'Backup/1_3a_Updated_Magnolia Park_SWMM.inp','3a_sep_alt.inp':s/'Backup/0_3a_Updated_Magnolia Park_SWMM.inp','Gage1.dat':f/'SWMM/Rainfall/Gage1.dat'}
 meta={}
 for i in (0,50,80):
  files[f'archive_{i}.csv']=d/'csv files_swmm output'/f'inlet_swmm_{i}_perc_clogged_output.csv'
 for k,q in files.items():
  print(k,flush=True)
  meta[k]={'original_path_under_Materials':q.relative_to(m).as_posix(),'source_sha256':hashlib.sha256(q.read_bytes()).hexdigest()}
  target=SRC/k
  if k.endswith('csv'):
   with q.open() as inp,target.open('w',newline='') as out:
    rows=csv.reader(inp); writer=csv.writer(out,lineterminator='\n')
    cols=list(zip(next(rows),next(rows),next(rows)))
    keys=[('system','','rainfall'),('system','','runoff'),('link','ST4','flow'),('node','SEM5','lateral_inflow'),('system','','outflow'),('system','','flooding')]
    jj=[0]+[cols.index(x) for x in keys]
    writer.writerow('time,rain_in_h,runoff,ST4,SEM5_lateral,outflow,flooding'.split(','))
    for r in rows:writer.writerow([r[j] for j in jj])
    meta[k]['columns']=keys
  elif k.endswith('dat'):
   target.write_text('\n'.join(l for l in q.read_text().splitlines() if len(l.split())==7 and l.split()[1:3]==['2019','9'] and 14<=int(l.split()[3])<=22)+'\n')
  else:
   # Portable copy: only the obsolete drive-specific rain path changes.
   target.write_bytes(re.sub(rb'(?im)(\bFILE\s+)"[^"]+Gage1\.dat"',rb'\1"Gage1.dat"',q.read_bytes()))
  meta[k]['copy_sha256']=hashlib.sha256(target.read_bytes()).hexdigest()
 (SRC/'sources.json').write_text(json.dumps(meta,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))

