from engine import *
def cases():
 result=[('native_3','3',None,{},True),('native_3a','3a',None,{},True)]
 opts={'REPORT_STEP':'00:01:00'}
 for model,typ in [('3a_sep','all'),('3a_sep','ST4'),('3a_sep','pair'),('3a_sep_alt','alt')]:
  for i in ([0,50,80] if typ=='all' else [0] if typ=='alt' else [80]):
   clog={'*':i} if typ in ('all','alt') else {'ST4':i} if typ=='ST4' else {'ST4':i,'ST5':i}
   result.append((f'{typ}_{i}',model,clog,opts,True))
 for step,trials in [(15,32),(5,32),(2,32)]:
  for i in (0,80):
   result.append((f'dt{step}_it{trials}_{i}','3a_sep',{'*':i},dict(opts,ROUTING_STEP=f'0:00:{step:02}',MAX_TRIALS=str(trials)),True))
 return result
if __name__=='__main__':batch(cases(),sys.argv[1],'checks',int(sys.argv[2]) if len(sys.argv)>2 else 12)

