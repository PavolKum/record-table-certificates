"""Only sigmas and masks are exported. No solver code, stored bounds or caches."""
import os,sys,hashlib,subprocess
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
os.chdir(here)
data=Path(os.environ['NETWORKS'])
cert=Path(os.environ.get('CERTS',here.parent/'ktsp'))
grid=int(sys.argv[1])
stem=f'asteroids_40_{grid}'
h=cert/'certificates'/(stem+'.cert.npz')
tour=cert/'tours'/(stem+'.sol')
for f in [h,tour]:
    print(f.name,hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
os.environ['DOTNET_PROCESSOR_COUNT']='1'
subprocess.run(['dotnet','build','-c','Release','-m:1','--disable-build-servers'],check=True)
out=here/'bin'/f'{grid}.bin'
with np.load(h,allow_pickle=False) as a,out.open('wb') as b:
    for r in ([31] if grid==161 else [20,22]):
        np.rint(a['sigmas'][r]*10**8).astype('<i8').tofile(b)
        a['Ms'][r].astype('<u8').tofile(b)
subprocess.run(['dotnet','bin/Release/net8.0/Audit.dll',str(grid),data/(stem+'.ektsp'),tour,out,*sys.argv[2:]],check=True)
