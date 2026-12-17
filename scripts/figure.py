"""Vector figure from SWMM schematic coordinates and the 3 archived peak pairs."""
from analysis import sections
from engine import *
from collections import defaultdict
def svg():
 z=sections('3a_sep')
 rows=[r for r in csv.DictReader((DEST/'peak_comparison.csv').open()) if r['source']=='archive']
 assert len(rows)==3
 out=[];add=out.append
 dark='#172e3b';st='#aa421e';blue='#135b7b';road='#58636b';fnt='Times New Roman, Times, serif'
 add(f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="figtitle figdesc" viewBox="0 0 624 222" font-family="{fnt}" font-size="15" fill="{dark}"><title id="figtitle">Magnolia Park drainage model and change in peak flow</title><desc id="figdesc">ST4 is a street link. At 80 percent clogging the archived ST4 peak rose by 105.5 percent, while the modeled system outflow peak rose by 10.6 percent.</desc>')
 def label(x,y,text,style='',a='start'):
  add(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{a}" {style}>{text}</text>')
 def path(seg,color,width=1,style=''):
  add(f'<path d="{seg}" fill="none" stroke="{color}" stroke-width="{width}" {style}/>')
 def line(x1,y1,x2,y2,color,width=1,style=''):
  path(f'M{x1:.2f} {y1:.2f} L{x2:.2f} {y2:.2f}',color,width,style)
 def point(x,y,typ):
  if typ=='out':
   add(f'<path d="M{x:.2f} {y-5.4:.2f}l5.6 9.3h-11.2Z" fill="{dark}" stroke="white" stroke-width="1"/>')
  else:add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.8" fill="white" stroke="{blue}" stroke-width="1.5"/>')
 def rect(x,y,w,h,c):
  add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}"/>')
 bold='font-weight="bold"'
 label(0,15,'(a)  Magnolia Park, Houston',bold)
 label(295,15,'(b)  Change in peak flow from baseline (%)',bold)
 line(279,4,279,217,'#bdc8cd',.85)
 def pos(u,v):return (16+(float(u)+2006.577)*.0166,22+(10060.45-float(v))*.0166)
 co={k:pos(x,y) for k,x,y in z['COORDINATES']}
 polys=defaultdict(list)
 for k,x,y in z['POLYGONS']:polys[k].append(pos(x,y))
 for name,pts in polys.items():
  pts=' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
  add(f'<polygon points="{pts}" fill="#f1f3f3" stroke="#bbc4c7" stroke-width=".76"><title>{name}</title></polygon>')
 links={a:(u,v) for a,u,v,*_ in z['CONDUITS']}
 for kind in ['ST','SE','C']:
  for a,(u,v) in links.items():
   if not a.startswith(kind):continue
   add(f'<g><title>{a} · {u} to {v}</title>')
   line(*co[u],*co[v],road if kind=='ST' else blue,1.7 if kind=='ST' else 1.5,'stroke-dasharray="4 2"' if kind=='SE' else '')
   add('</g>')
 a,b=links['ST4'];line(*co[a],*co[b],st,4)
 for v in sorted(set(links[r[0]][1] for r in z['INLET_USAGE'])):point(*co[v],'in')
 for v,*_ in z['OUTFALLS']:point(*co[v],'out')
 x=(co[a][0]+co[b][0])/2;y=co[b][1]
 label(x,y-6,'ST4',bold+f' fill="{st}" stroke="white" stroke-width="3.8" paint-order="stroke"','middle')
 line(0,210,17,210,road,2);label(21,215,'Street')
 line(69,210,88,210,blue,1.8,'stroke-dasharray="5 2"');label(92,215,'Pipe')
 point(135,210,'in');label(143,215,'Inlet')
 point(194,210,'out');label(204,215,'Outfall')
 rect(324,28,13,10,st);label(343,38,'ST4 street flow')
 rect(462,28,13,10,blue);label(481,38,'System outflow')
 zero=174
 for k in (0,25,50,75,100):
  y=zero-k*1.04
  line(327,y,621,y,dark if k==0 else '#cbd4d7',1 if k==0 else .75)
  label(320,y+5,str(k),'','end')
 for i,r in enumerate(rows):
  x=[371,470,569][i]
  for j,(a,c) in enumerate([('ST4',st),('outflow',blue)]):
   v=float(r[a+'_change_pct']);center=x-19+j*38;h=v*1.04
   rect(center-12,zero-max(.9,h),24,max(.9,h),c)
   if v:label(center,zero-h-5,f'{v:.1f}',f'fill="{c}" font-weight="bold"','middle')
  label(x,191,r['clog_pct']+'%','','middle')
 label(371,165,'Baseline','','middle')
 label(474,215,'Inlet clogging','','middle')
 add('</svg>')
 return ''.join(out)
if __name__=='__main__':(DEST/'Figure_1.svg').write_text(svg(),encoding='utf-8')

