"""Render the actual baseline INP network using the stored SWMM schematic coordinates."""
from pathlib import Path
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.lines import Line2D

ROOT=Path(__file__).resolve().parents[1]
src=ROOT/'output'/'qa_05_0'/'model.inp'
def sections(path):
    data=defaultdict(list)
    field=None
    for line in path.read_text(encoding='latin1').splitlines():
        text=line.partition(';')[0].strip()
        if not text: continue
        if text.startswith('['):
            field=text.strip('[]').upper()
        else:
            data[field].append(text.split())
    return data
z=sections(src)
xy={k:(float(x),float(y)) for k,x,y in z['COORDINATES']}
polygons=defaultdict(list)
for k,x,y in z['POLYGONS']:polygons[k].append((float(x),float(y)))
vertices=defaultdict(list)
for k,x,y in z['VERTICES']:vertices[k].append((float(x),float(y)))
links={a:(u,v) for a,u,v,*_ in z['CONDUITS']}
street={x[0] for x in z['XSECTIONS'] if x[1]=='STREET'}
inlets={links[x[0]][1] for x in z['INLET_USAGE']}
outlets={x[0] for x in z['OUTFALLS']}
assert len(polygons)==48 and len(links)==77 and len(street)==36 and len(z['INLET_USAGE'])==31 and len(inlets)==23 and len(outlets)==3
def line(a):
    u,v=links[a]
    return [xy[u],*vertices[a],xy[v]]
fig,ax=plt.subplots(figsize=(10.0,8.4))
fig.patch.set_facecolor('white')
fig.subplots_adjust(left=.035,right=.965,bottom=.19,top=.86)
ax.set_aspect('equal')
ax.add_collection(PolyCollection(list(polygons.values()),facecolor='#edf1f2',edgecolor='#aebbc1',linewidth=.9,zorder=1))
ax.add_collection(LineCollection([line(a) for a in links if a in street],colors='#455d66',linewidths=2.0,zorder=3))
ax.add_collection(LineCollection([line(a) for a in links if a not in street],colors='#176c94',linewidths=1.7,linestyles=(0,(4,2.6)),zorder=4))
ax.add_collection(LineCollection([line('ST4')],colors='#ad4420',linewidths=4.0,zorder=5))
ax.scatter(*zip(*(xy[k] for k in inlets)),s=38,facecolors='white',edgecolors='#176c94',linewidths=1.55,zorder=6)
ax.scatter(*zip(*(xy[k] for k in outlets)),s=100,marker='^',facecolors='#163143',edgecolors='white',linewidths=.8,zorder=8)
for k in sorted(outlets):
    x,y=xy[k]; ax.annotate(k,(x,y),xytext=(7,7),textcoords='offset points',fontsize=9,weight='bold',color='#163143',zorder=9,path_effects=[pe.withStroke(linewidth=2.8,foreground='white')])
pts=line('ST4');x=(pts[0][0]+pts[-1][0])/2;y=(pts[0][1]+pts[-1][1])/2
ax.annotate('ST4',(x,y),xytext=(0,8),textcoords='offset points',ha='center',fontsize=13,weight='bold',color='#ad4420',path_effects=[pe.withStroke(linewidth=3.4,foreground='white')],zorder=9)
ax.autoscale_view();ax.margins(.04);ax.set_axis_off()
fig.text(.05,.948,'Magnolia Park, Houston, Texas',color='#17313d',fontsize=23,weight='bold')
fig.text(.05,.908,'EPA SWMM 5.2 drainage network  |  2019 rainfall baseline',color='#425763',fontsize=13)
fig.text(.05,.878,'48 subcatchments  •  77 links  •  31 inlet assignments  •  3 modeled outfalls',color='#425763',fontsize=10.7)
fig.legend(handles=[
    Line2D([0],[0],color='#455d66',lw=2,label='Street link'),
    Line2D([0],[0],color='#176c94',lw=2,ls='--',label='Pipe / outlet connection'),
    Line2D([0],[0],color='#ad4420',lw=3,label='ST4'),
    Line2D([0],[0],color='#176c94',marker='o',markerfacecolor='white',lw=0,ms=6,label='Inlet position'),
    Line2D([0],[0],color='#163143',marker='^',lw=0,ms=8,label='Modeled outfall'),
],loc='lower center',bbox_to_anchor=(.5,.083),ncol=3,frameon=False,fontsize=11,handlelength=2.1)
fig.text(.05,.04,'Drawn directly from the baseline SWMM input file (model coordinates; no basemap).',fontsize=9,color='#596973')
fig.text(.05,.019,'Three modeled street outlets do not establish actual stream discharge.',fontsize=9,color='#596973')
fig.savefig(ROOT/'figures'/'Houston_SWMM_Model.png',dpi=240)
fig.savefig(ROOT/'figures'/'Houston_SWMM_Model.pdf')
