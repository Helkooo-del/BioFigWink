"""Fetch the public data into input/. Validate cached inputs before reuse."""
import hashlib
import json
from pathlib import Path
import struct
from urllib.request import Request, urlopen
import zlib

meta=json.loads(Path(__file__).with_name('sources.json').read_text())
root=Path('input')
root.mkdir(exist_ok=True)

def get(url,start=None,end=None):
    headers={'User-Agent':'BioFigWink/1.0'}
    if start is not None:
        headers['Range']=f'bytes={start}-{end}'
    with urlopen(Request(url,headers=headers),timeout=180) as resp:
        data=resp.read()
        if start is not None and resp.status==200:
            data=data[start:end+1]
        return data

def field(code,offset,size,crc,member):
    # Fixed ranges in the BBBC014v1 ZIP from its central directory.
    b=get(meta['archive'],offset,offset+size+92)
    n,extra=struct.unpack_from('<HH',b,26)
    if b[:4]!=b'PK\x03\x04' or b[30:30+n].decode()!=member or n+extra!=63:
        raise ValueError(f'Unexpected archive layout for {code}')
    raw=zlib.decompress(b[30+n+extra:],-15)
    if zlib.crc32(raw)!=crc:
        raise ValueError(f'Archive CRC failed for {code}')
    return raw

fields={row[0]+'.bmp':row for row in meta['fields']}
for name,sha in sorted(meta['sha256'].items()):
    file=root/name
    if file.exists():
        b=file.read_bytes()
    elif name in fields:
        b=field(*fields[name])
    else:
        b=get(meta['urls'][name])
    if hashlib.sha256(b).hexdigest()!=sha:
        raise ValueError(f'Source mismatch for {name}. Check upstream version before proceeding.')
    if not file.exists():
        file.write_bytes(b)
    print(name,sha)
