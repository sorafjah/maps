import os,json,sys,shapely
import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc
p=os.environ.get('HTTPS_PROXY')
s=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=p,tls_ca_file_path=os.path.expanduser('~/.ccr/ca-bundle.crt'))
B=(135.4885,34.6590,135.5155,34.6790)
f=(pc.field('bbox','xmin')<B[2])&(pc.field('bbox','xmax')>B[0])&(pc.field('bbox','ymin')<B[3])&(pc.field('bbox','ymax')>B[1])
th,ty=sys.argv[1:3];d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={th}/type={ty}/',filesystem=s,format='parquet')
cl=['geometry','class','subtype','names']
T=d.to_table(filter=f,columns=cl).to_pylist()
for r in T: r['wkt']=shapely.from_wkb(r.pop('geometry')).wkt
json.dump(T,open(f'data2/{ty}.json','w'),default=str,ensure_ascii=False);print(ty,len(T))
