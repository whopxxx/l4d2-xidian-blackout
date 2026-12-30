"""Build an optional offline route comparison from the shipping NAV and BSP."""
from pathlib import Path
import argparse,os,sys,pickle,json,base64,hashlib
import numpy as np
import scipy.sparse.csgraph as cs
root=Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0,'src')
from xdu import chapters,scenario,transition_check as tc,action_check as ac
from xdu.planning import Graph
from source import HIDE
import check_flow as f

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('dir',nargs='?',type=Path,default=Path('build/release120'))
release=cli.parse_args().dir
def scene(i):
 return pickle.loads(Path(f'build/trial94/xd_signal{i}.pkl').read_bytes())

base=Path('build/trial94')
proof=json.loads((release/'verification.json').read_text(encoding='utf8'))
manifest={m['name']:m for m in proof['maps']}
assert list(manifest)==[ch.name for ch in chapters.CHAPTERS]
def compiled(s):
 p=base/s.ch.name
 bsp=p.with_suffix('.bsp');nav=p.with_suffix('.nav')
 for x in (bsp,nav):
  assert hashlib.sha256(x.read_bytes()).hexdigest()==manifest[s.ch.name]['sha256'][x.suffix[1:]],x
 c=object.__new__(ac.Cut);c.n=s.chapter
 c.nav(nav.read_bytes(),bsp.stat().st_size)
 return Graph(dict(rects=[(q[0],q[1],q[3],q[4]) for q in c.rects],elevations=[(q[2],q[5],q[6],q[7]) for q in c.rects],retained_ground=len(c.rects),links=[[ln] for ln in c.edges]))
def paths(s,g):
 f.liftcars=set()
 m=[t['pos'] for t in s.tasks if t['act'] in scenario.REQUIRED]
 if s.chapter==15:m=[(*s.target,6)]
 if s.chapter==14:m=[m[0],*f.car(s,'se',(6,934)),m[1],*f.car(s,'sw',(934,6))]
 pts=[(*s.start,5),*m,(*s.end,5)]
 return f.way(s,g,pts)[0]
def fence(o):
 return o.group=='detour' and o.b[2]==0 and o.b[5] in (128,132,138,145) and o.mats[0]==HIDE
NOTES=[
['东门 · 校史馆 · 远望谷 · 终南泳馆','行政楼南厅按 E 送电。穿过体育馆，去游泳馆地下设备层开泵排水，从南口上楼。','沿途可以去校友之家和体育馆副馆。泳馆南侧更衣区是本章唯一的换章点。'],
['网安大楼 · 会议中心 · 家属区','从网安大楼内庭往南，经会议中心进入家属区。联防警报响起后，赶到街角按 E 消音。','进街区前检查补给。留意敞斗皮卡和开着后门的救护车。'],
['丁香 14 · 丁香餐厅 · 南操场 · 大活','打断丁香 14 号楼北门左侧的挂锁。穿过餐厅，沿跑道往北，经小剧场走东桥。','避开警报车。小剧场控制台附近可以找到胆汁瓶。'],
['教学楼 · 图书馆 · 礼仪广场 · 钟楼','经图书馆一楼去礼仪广场。展台取稿后，两分半内到 E 楼西穿堂接通回路，去南侧林道交稿。','图书馆里慢走。取稿才开始计时，丢了按 E 拾回。交稿后全队越过南线。'],
['信远两区 · 竹园 · 校医院 · 竹园餐厅','从信远楼去校医院，在一楼西药房背上药箱，到北门雨棚下的推床交接。继续穿过竹园宿舍和餐厅。','一楼西北诊室有应急柜。竹园餐厅窗口可以按取餐铃。'],
['老综 · 新综 · 海棠 18 · 707','到老综北二楼按 E 取快递，穿过新综，乘东南角电梯上七楼。在 707 左室按 E 带走肥嘟嘟。','去西南角下楼。如果轿厢不在七层，先按门外的呼梯键。出西门沿海棠 7 号楼和 10 号楼之间的路西行。'],
['北操场 · 西看台 · 西北门','到西看台下用电台呼叫救援。找到 13 桶汽油，回到发电机旁按住左键加油。','取油顺序自定。加满后不用等坦克，在西北门军车旁集合。']]
ITEMS=dict(pain_pills='止痛药',adrenaline='肾上腺素',crowbar='撬棍',pistol='手枪',tonfa='警棍',
           frying_pan='平底锅',molotov='燃烧瓶',pipe_bomb='土制炸弹',vomitjar='胆汁瓶')
views=json.loads(Path('src/xdu/vistas.json').read_text('utf-8'))
assert json.loads(Path('build/campus-tour/poses.json').read_text('utf8'))==views,'Run tools/campus_tour.py first'
records=[]
for i in chapters.IDS:
 s=scene(i);g=compiled(s);path=paths(s,g);z=s.campus_origin
 chk=tc.check_course(s,path,bsp=tc.BSP(base/(s.ch.name+'.bsp')),step=4)['segments']
 assert not chk, (i,str(chk)[:300])
 def xy(p):return [round(float(a+b),1) for a,b in zip(p[:2],z)]
 d=s.chart; r=d['rect']; o=d['origin'];sc=d['scale']
 frame=[xy([(r[0]-o[0])/sc,(o[1]-r[1])/sc]),xy([(r[2]-o[0])/sc,(o[1]-r[3])/sc])]
 def outof(arr):
  pr=np.array(arr)[:,:2]*[sc,-sc]+o
  return np.linalg.norm(pr-np.clip(pr,r[:2],r[2:]),axis=1)
 assert max(outof(path))<.5 and max(outof(s.course))<.5
 costs=cs.dijkstra(g.graph,directed=True,indices=g.snap((*s.start,5))[0])
 hits=outof(g.center)[np.isfinite(costs)]
 fs=[]
 for a,b,k in s.shuts:
  fs.append([xy(a),xy(b),s.diversions[k][0]])
 for p in s.boxes:
  if fence(p) and p.b[5] in (132,138):
   x,y,_,X,Y,_=p.b
   fs.append([xy((x,(y+Y)/2)),xy((X,(y+Y)/2)),'mesh'])
 shots=[]
 for v in views:
  if v['ch'] not in s.ch.sectors: continue
  u=v['id'];uri=Path('build/campus-tour/'+u+'.webp.txt').read_text(encoding='utf-8').strip()
  assert uri.startswith('data:image/webp;base64,')
  shots.append(dict(id=u,pt=v['pos'][:2],title=v['title'],uri=uri,yaw=v['pos'][3],z=v['pos'][2]))
 obj=[]
 for t in s.tasks:
  if t['act'] in scenario.REQUIRED:
   obj.append([xy(t['pos']),t['label'],t['pos'][2]])
 if i==15:obj=[[xy(s.scavenge[k]),title] for k,title in [('radio','电台'),('nozzle','注油口')]]
 cans=[[xy(pt),name,pt[2]] for pt,name in zip(s.scavenge['cans'],s.scavenge['labels'])] if i==15 else []
 finds=[[xy(row['pos']),('车内' if row['kind']=='vehicle' else '室内')+' · '+ITEMS[row['items'][0]],row['pos'][2]] for row in s.stores if row.get('discovery')]
 record=dict(finds=finds,n=i,number=s.ch.number,sectors=list(s.ch.sectors),name=s.ch.title,notes=NOTES[s.ch.number-1],draw=[xy(q)+[round(q[2])]for q in s.course],fast=[xy(q)+[round(q[2])]for q in path],
             lengths=[f.span(s.course),f.span(path)],frame=frame,barriers=fs,sights=shots,goals=obj,cans=cans,
             clipped=int((hits>5).sum()),severity=round(float(max(hits)),1))
 records.append(record)
 print(i,record['name'],record['lengths'],record['severity'],flush=True)
data=dict(ch=records,version=proof['version'],base='data:image/webp;base64,'+base64.b64encode(Path('build/walk/chart.webp').read_bytes()).decode('ascii'),bounds=json.loads(Path('build/walk/chart_info').read_text(encoding='utf8'))['bounds'])
output=release/'路线与地标对照.html'
template=Path(__file__).with_name('route_atlas.html').read_text('utf8')
if 'CAMPUS_JSON' in template:
 output.write_text(template.replace('CAMPUS_JSON',json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')),encoding='utf8')
 print(output,output.stat().st_size)
