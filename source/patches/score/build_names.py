"""Index FM27's English display names and Chinese aliases for the scoreboard patch."""
from pathlib import Path
from compression import zstd
from collections import defaultdict
import struct,sys,re,gzip,hashlib
def check(ok,label):
    if not ok:raise ValueError(label)
def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]
def readstr(b,p):
    end=p+4+u32(b,p)
    check(end<=len(b),'string overrun')
    return b[p+4:end].decode('utf8').replace('\u200b','').strip(),end
def member(path,name):
    raw=path.read_bytes()
    base=raw.index(b'\x02\x01fmf.\x08\x00\x00')
    index=zstd.decompress(raw[base+18+struct.unpack_from('<Q',raw,base+9)[0]:])
    token=struct.pack('<I',len(name))+name.encode()+b'\x04\0\0\0.dat'
    pos=index.index(token)+len(token)
    start,n,size=struct.unpack_from('<QQQ',index,pos)
    start+=base+26
    b=zstd.decompress(raw[start:start+n])
    check(len(b)==size and b.startswith(b'\x03\x01tad.'),'database member')
    return b
def english(b):
    records={}
    p=13
    for i in range(u32(b,8)):
        check(b[p] in (0,12),'club flags')
        p+=27+(4 if b[p]==12 else 0)
        full,p=readstr(b,p)
        short,p=readstr(b,p)
        idx,uid,uid2=struct.unpack_from('<III',b,p+3)
        check(idx==i and uid not in records,'club index')
        p+=15
        records[uid]=next((x for x in (short,full) if re.search('[A-Za-z]',x) and not cjk.search(x)),'')
    check(p+9==len(b),'club trailer')
    return records
def chinese(b):
    p=12
    for _ in range(u32(b,8)):
        uid=u32(b,p)
        p+=4
        names=[]
        for k in range(7):
            if k==6:p+=4
            value,p=readstr(b,p)
            if k in (0,1,4):p+=1
            if k in (0,1,2,3,4,6):names.append(value)
        yield uid,names
    check(p==len(b),'language table end')
cjk=re.compile('[\u3400-\u9fff\uf900-\ufaff]')
strip=re.compile(r'[\s\u200b\ufeff]+')
command=re.compile(r'^\s*"CLUB_(?:LONG|SHORT|6LETTER|3LETTER)_NAME_CHANGE"\s+(\d+)\s+"([^"]+)"',re.I)
def build(game,out):
    latest=sorted((game/'shared/data/database/db').glob('27*/*_fm/client_db.dat'))[-1].parent
    clubs=english(member(latest/'client_db.dat','table_3'))
    translations=dict(chinese(member(latest/'lang_db.dat','1000002_3')))
    check(clubs.keys()==translations.keys(),'language versus original club IDs')
    aliases=defaultdict(set)
    def add(uid,text):
        if uid in clubs and cjk.search(text):
            aliases[strip.sub('',text)].add(uid)
    for uid,names in translations.items():
        for s in names:add(uid,s)
    extra=0
    for file in sorted((latest.parent/'lnc').rglob('*.lnc')):
        data=file.read_bytes()
        enc='utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
        for line in data.decode(enc,errors='replace').splitlines():
            m=command.match(line)
            if m:
                add(int(m[1]),m[2])
                extra+=1
    def clean(s):return ' '.join(s.split())
    rows=[f'{i}\t{clean(name)}\n' for i,name in sorted(clubs.items()) if name]
    # Keep only one-to-one aliases. A duplicated Chinese name requires a club ID.
    keys=[f'{next(iter(ids))}\t{name}\n' for name,ids in sorted(aliases.items()) if len(ids)==1 and clubs[next(iter(ids))]]
    blob=(''.join(rows)+'\n'+''.join(keys)).encode()
    with out.open('wb') as f, gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=6) as z:z.write(blob)
    print(f'PASS {len(clubs)} club rows aligned by UID, {len(rows)} Latin display names, {extra} lnc entries, {len(keys)} unique Chinese aliases, {sum(len(s)>1 for s in aliases.values())} ambiguous aliases excluded.')
    print('Names sha256',hashlib.sha256(blob).hexdigest())
if __name__=='__main__':
    build(Path(sys.argv[1]),Path(__file__).with_name('names.gz'))
