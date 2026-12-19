# Tạo dữ liệu STARS / NAMED / LINES / CONS cho index.html từ thư mục data/ của gói npm d3-celestial.
# Cách dùng: python3 build_data.py <đường_dẫn_d3-celestial/data> data.js
import json,sys
d=sys.argv[1]
L=json.load(open(d+'/constellations.lines.json'))
C=json.load(open(d+'/constellations.json'))
S=json.load(open(d+'/stars.6.json'))
N=json.load(open(d+'/starnames.json'))
stars=[];named=[]
for f in S['features']:
  m=f['properties']['mag']
  if m>5.3: continue
  ra,de=f['geometry']['coordinates']
  try: bv=float(f['properties']['bv'])
  except: bv=0.6
  stars+= [round(ra%360,3),round(de,3),round(m,2),round(bv,2)]
  nm=N.get(str(f['id']),{}).get('name','')
  if nm and m<2.6: named.append([nm,round(ra%360,3),round(de,3),m])
lines={}
for f in L['features']:
  lines[f['id']]=[[[round(p[0]%360,3),round(p[1],3)] for p in seg] for seg in f['geometry']['coordinates']]
cons={}
for f in C['features']:
  ra,de=f['geometry']['coordinates']
  cons[f['id']]=[f['properties']['name'],round(ra%360,2),round(de,2),int(f['properties']['rank'])]
out='const STARS='+json.dumps(stars,separators=(',',':'))+';\nconst NAMED='+json.dumps(named,ensure_ascii=False,separators=(',',':'))+';\nconst LINES='+json.dumps(lines,separators=(',',':'))+';\nconst CONS='+json.dumps(cons,ensure_ascii=False,separators=(',',':'))+';\n'
open(sys.argv[2],'w').write(out)
print(len(stars)//4,len(named),len(lines),len(cons),len(out))
