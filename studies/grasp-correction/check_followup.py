"""Recompute aggregate results and change the mix of simulated jobs."""
import json
from pathlib import Path
from argparse import ArgumentParser

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--stress',type=int,default=50,choices=range(101),metavar='PERCENT')
    args=parser.parse_args()
    model=json.loads(Path(__file__).with_name("followup.json").read_text())
    for engine,row in model.items():
        print(engine)
        rates={}
        for name,x in row['methods'].items():
            a,b=x['original'],x['added']
            assert 0<=a<=1024 and 0<=b<=1024 and a+b==x['pickups']
            assert 0<=x['errors']<=row['retries']<=row['requests']<=2048
            assert 0<=row['extra_images']<=row['requests']
            sec=2*2048+.12*row['requests']+.25*row['extra_images']+2.25*row['retries']+3*(a+b)+10*(2048-a-b)
            rates[name]=3600*(a+b)/sec
            assert abs(rates[name]-x['modeled_per_hour'])<.00001
        u,h=[row['methods'][name] for name in ('adaptive','halfway')]
        assert u['pickups']-h['pickups']==row['rescued']-row['lost']
        assert u['pickups']-row['rescued']==h['pickups']-row['lost']>=0
        assert h['pickups']+row['rescued']<=2048
        delta=[u[x]-h[x] for x in ('original','added')]
        diff=((100-args.stress)*delta[0]+args.stress*delta[1])*10/1024
        print('Net pickups in the two halves',delta)
        print('Adaptive minus halfway in modeled pickups/hour',round(rates['adaptive']-rates['halfway'],2))
        print('Estimated extra pickups per 1,000 jobs at the selected mix',round(diff,2))
        for k,bounds in row['reported_intervals'].items():
            other=rates['halfway'] if k=='halfway' else max(v for name,v in rates.items() if name!='adaptive')
            assert abs(rates['adaptive']-other-bounds[0])<.00001 and bounds[1]<=bounds[2]
    print('Aggregate checks passed. Reported intervals require the original batches to reproduce.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions.')
    main()
