"""Build both FMScoreboard compatibility overlays using a supplied Megapack."""
import sys, json, shutil, gzip
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skin-build'))
from zipfile import ZipFile
from pipeline import AA, PLATFORM, copy_assets, update_catalog
from unity_bundle import objects, catalog_record, check, sha
from verify_r7_1 import MATCH
from build_27_2_1 import catalog
from package_r7_1 import write_package

if len(sys.argv) not in (6, 7):
    raise SystemExit("merge.py STOCK R762_MAP R762_NO_MAP MEGAPACK NEW_OUTPUT [MATCH_BUNDLE]")
stock, standard, nomap, pack, here = (Path(arg).resolve() for arg in sys.argv[1:6])
here.mkdir(parents=True,exist_ok=False)
out=here/'output'
board=Path(sys.argv[6]) if len(sys.argv)>6 else pack/MATCH
payload=here/'payload'
payload.mkdir()
out.mkdir()
def digest(path):
    return sha(path.read_bytes())
def zipped(key, data):
    (payload/key).write_bytes(gzip.compress(data,compresslevel=9,mtime=0))
def raw(path):
    return {k:v.get_raw_data() for k,v in objects(path)[1].items()}
rows=json.loads((Path(__file__).resolve().parents[1]/'skin-build/assets.json').read_bytes())
donor='c4821e0a682431565acad82ad4064f5ac58c68e12e1e9224218b5cdeb0cce19d'
check(digest(board)==donor,'Wrong scoreboard UI input')
check(digest(pack/'FMScoreboards.dll')=='cc9b58d886d95191bf54d4cbcc8b4ab5f3be664daed1ad10107db70370ce737c','Scoreboard DLL')
check(digest(pack/'FMBroadcast.dll')=='810fc95c6b57a6f9f089fa93161afb106a32b009c82e49c8abc17a8c0b2bf145','Broadcast DLL')
assets=[p for p in (pack/'BroadcastAssets').rglob('*') if p.is_file()]
check(len(assets)==1023 and sum(p.stat().st_size for p in assets)==117462711,'Asset inventory')
files=sorted(assets,key=lambda p:p.as_posix())+[pack/'FMBroadcast.dll',pack/'FMScoreboards.dll']
index={}
for p in files:
    key=p.relative_to(pack).as_posix()
    check(p.suffix.lower() in {'.png','.jpeg','.otf','.ttf','.txt','.zip','.bundle'} or key in ('FMBroadcast.dll','FMScoreboards.dll'),'Invalid extension')
    check(not any(c in key for c in '\t\r\n:') and key.lower() not in index,key)
    index[key.lower()]=digest(p)+'\t'+key+'\n'
zipped('boardFiles',''.join(index.values()).encode())
print('Fingerprinted',len(index),'user plugin files. No third-party DLL or artwork embedded.')
for name,folder in [('stock_2721',stock),('r7_6_2',standard),('r7_6_2_no_map',nomap)]:
    for r in rows:
        check(digest(folder/r['path'])==r[name],r['path'])
original=raw(stock/PLATFORM/MATCH)
extra=raw(board)
base=raw(standard/PLATFORM/MATCH)
check(original.keys()==extra.keys()==base.keys() and len(base)==491,'Different object inventory')
skin_changes={i for i in base if original[i]!=base[i]}
new_changes={i for i in extra if original[i]!=extra[i]}
check(len(skin_changes)==13 and len(new_changes)==3 and not skin_changes&new_changes,'Incompatible edits')
expected={i:(extra[i] if i in new_changes else base[i]) for i in base}
check(digest(standard/PLATFORM/MATCH)==digest(nomap/PLATFORM/MATCH),'Different map match files')
changed={(PLATFORM/MATCH).as_posix(),(AA/'catalog.bin').as_posix(),(AA/'catalog.hash').as_posix()}
changes={}
for key,old,suffix in [('board_map','r7_6_2','Map'),('board_no_map','r7_6_2_no_map','NoMap')]:
    source=standard if old=='r7_6_2' else nomap
    target=here/key
    copy_assets(source,target)
    path=target/PLATFORM/MATCH
    before=catalog_record(path)
    if key=='board_map':
        bundle,items=objects(path)
        names={i:items[i].peek_name() for i in new_changes}
        check(set(names.values())=={'OverviewPrototype','OverviewHeader','inlineStyle'},str(names))
        print('Merge',names)
        side={k:sha(v.bytes) for k,v in bundle.files.items() if not hasattr(v,'objects')}
        for i in new_changes:
            items[i].set_raw_data(extra[i])
        path.write_bytes(bundle.save(packer='lz4'))
        changes={'skin':{k:items[k].peek_name() for k in sorted(skin_changes)},'scoreboard':names}
    else:
        shutil.copyfile(here/'board_map'/PLATFORM/MATCH,path)
    bundle,items=objects(path)
    check(side=={k:sha(v.bytes) for k,v in bundle.files.items() if not hasattr(v,'objects')},'Stream mismatch')
    check({k:v.get_raw_data() for k,v in items.items()}==expected,'Object mismatch')
    for i in new_changes:
        check(items[i].read_typetree()==objects(board)[1][i].read_typetree(),'Scoreboard reference changed')
    after=catalog_record(path)
    update_catalog(target,[(MATCH,before,after)])
    check(catalog(source).replace(before,after)==catalog(target),'Unrelated catalog change')
    for r in rows:
        r[key]=digest(target/r['path'])
        check(r[key]==r['r7_6_2_'+('no_map_' if key.endswith('no_map') else '')+'scoreboard'], r['path'])
    check({r['path'] for r in rows if r[key]!=r[old]}==changed,'Changed file set')
    archive=out/('R7.6.2-Scoreboard-'+suffix+'.zip')
    write_package(archive,{rel:(target/rel).read_bytes() for rel in changed})
    with ZipFile(archive) as z:
        check(set(z.namelist())==changed and z.testzip() is None,'Bad archive')
    print('PASS',key,'491/491 objects, 13 skin + 3 mod. Verified all catalog records and ZIP.')
(out/'assets.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
(here/'merge.json').write_text(json.dumps(changes,indent=2)+'\n',encoding='utf8')
cs=['// Generated by merge.py. Only the match bundle and both catalog files vary.',
    'internal static class BoardData {',
    '    internal const string OriginalBundle="'+donor+'";']
for i,r in enumerate(rows):
    if r['path'] not in changed:continue
    if r['path'].endswith('/catalog.hash'):
        cs+=['    internal const string Map="'+r['board_map']+'", NoMap="'+r['board_no_map']+'";']
    for opt in ('board_map','board_no_map'):
        zipped('s'+str(i)+opt,(here/opt/r['path']).read_bytes())
cs+=['    internal static string Hash(int i,bool map) {','        switch(i){']
for i,r in enumerate(rows):
    if r['path'] in changed:
        cs.append('        case %d: return map ? "%s" : "%s";'%(i,r['board_map'],r['board_no_map']))
cs+=['        default: return null;', '        }','    }','}']
(here/'BoardData.cs').write_text('\n'.join(cs)+'\n',encoding='ascii')
