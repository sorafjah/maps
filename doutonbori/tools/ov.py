import os,json,time
import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc, shapely
p=os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
s=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=p,tls_ca_file_path=os.path.expanduser('~/.ccr/ca-bundle.crt')) if p else fs.S3FileSystem(anonymous=True,region='us-west-2')
B=(135.4965,34.6650,135.5060,34.6722);R='2026-12-16.0'
f=(pc.field('bbox','xmin')<B[2])&(pc.field('bbox','xmax')>B[0])&(pc.field('bbox','ymin')<B[3])&(pc.field('bbox','ymax')>B[1])
for th,ty in [('base','water'),('base','infrastructure'),('base','land_use'),('buildings','building_part'),('transportation','segment'),('buildings','building')]:
    t=time.time()
    d=ds.dataset(f'overturemaps-us-west-2/release/{R}/theme={th}/type={ty}/',filesystem=s,format='parquet')
    T=d.to_table(filter=f).to_pylist()
    for r in T: r['wkt']=shapely.from_wkb(r.pop('geometry')).wkt
    json.dump(T,open(f'data/{ty}.json','w'),default=str,ensure_ascii=False);print(ty,len(T),round(time.time()-t),flush=True)
