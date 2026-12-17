from engine import *
def opts(step):
 return {'REPORT_STEP':'00:01:00','ROUTING_STEP':'0:00:'+step,'MAX_TRIALS':'32'}
def cases():
 return [(f'qa_{step}_{i}','3a_sep',{'*':i},opts(step),True) for step in ('05','02.5') for i in (0,50,80)]
if __name__=='__main__':batch(cases(),sys.argv[1],'stability',int(sys.argv[2]) if len(sys.argv)>2 else 6)
