"""Optional check for the local split archive. Rebuild Zenodo bytes in memory a block at a time."""
from pathlib import Path
import hashlib,sys,tarfile

base=Path(sys.argv[1])
headers=(base/'tar_headers.bin').read_bytes()
if len(headers)!=512*36: raise ValueError('header count')
md5=hashlib.md5()
total=0
for i in range(36):
    h=headers[i*512:(i+1)*512]
    item=tarfile.TarInfo.frombuf(h,'utf8','strict')
    md5.update(h)
    total+=512
    if item.isdir(): continue
    path=base/'networks'/Path(item.name).name
    if not item.isfile() or path.stat().st_size!=item.size: raise ValueError(path)
    sha=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(2**20),b''):
            md5.update(chunk)
            sha.update(chunk)
    if path.stem in ('asteroids_40_81','asteroids_40_161'):
        print(path.name,sha.hexdigest())
    pad=(-item.size)%512
    md5.update(bytes(pad))
    total+=item.size+pad
total+=1024
md5.update(bytes(1024))
print(total,md5.hexdigest())
if (total,md5.hexdigest())!=(4405793280,'4c6d40265cc627ac19dd5a1ab90bce9e'):
    raise ValueError('Zenodo record 14850862 checksum mismatch')
