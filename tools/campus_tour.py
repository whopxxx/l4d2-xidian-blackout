"""Publish an offline, first-person tour from the actual playable web meshes.

Run after rebuild.py. A test loads each deep link in one local browser page
and confirms the player hull, floor, view direction, and WebGL state before
exporting the rendered canvas. This does not start Steam or edit artwork.
"""
from pathlib import Path
import argparse
import json
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xdu import chapters
BY_SECTOR = {i:ch for ch in chapters.CHAPTERS for i in ch.sectors}
VIEWS = ROOT/'src/xdu/vistas.json'
SOURCE = Path(__file__).with_name('campus_tour.html')

CHECK = """async (v)=>{
  const [x,y,z,yaw,pitch]=v.pos;
  const wanted='#'+v.ch+'-view-'+v.id;
  location.hash=wanted;
  const until=performance.now()+16000;
  while(performance.now()<until){
    await new Promise(done=>setTimeout(done,32));
    const ok=!busy&&mode===routeByIndex.get(v.ch).index&&Math.hypot(player.at[0]-x,player.at[1]-y)<.1
      &&Math.abs(player.yaw/rad-yaw)<.02&&Math.abs(player.pitch/rad+pitch)<.02;
    if(!ok)continue;
    const q=ground(...player.at);
    if(!q.clear||Math.abs(q.floor-z)>.1||Math.abs(player.at[2]-z)>.1)
      throw Error('Unstable viewpoint '+wanted+' '+JSON.stringify([player.at,q,v.pos]));
    if(view.night!==v.night||view.torch!==!!v.torch)throw Error('Wrong light at '+wanted);
    const hidden=$('hud').hidden;
    $('hud').hidden=$('shade').hidden=true;
    draw();
    const img=$('world').toDataURL('image/webp',.905);
    if(view.gl.getError()||img.length<4500)throw Error('Blank or invalid canvas '+wanted);
    $('hud').hidden=$('shade').hidden=hidden;
    return img;
  }
  throw Error('Link did not reach '+wanted+' '+JSON.stringify([mode,player.at,v.pos,busy]));
}"""

def render(directory, points, cache):
    directory = directory.resolve()
    cache.mkdir(exist_ok=True,parents=True)
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,args=['--enable-unsafe-swiftshader'])
        page=browser.new_page(viewport={'width':1440,'height':810},device_scale_factor=1)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((directory/'preview.html').as_uri()+'#1',timeout=90000)
        page.wait_for_function("typeof ready!=='undefined'&&ready&&!busy&&mode===1",timeout=90000)
        assert page.evaluate("db.vistas")==points, "rebuild the preview first"
        for v in points:
            data=page.evaluate(CHECK,v)
            (cache/(v['id']+'.webp.txt')).write_text(data,'ascii')
            print(v['ch'], v['id'], len(data), flush=True)
        page.evaluate("location.hash='6-openpool'")
        page.wait_for_function("mode===15&&!busy&&player.at[1]<36000",timeout=16000)
        assert page.evaluate("ground(...player.at).clear")
        assert not errors,errors
        browser.close()
    (cache/'poses.json').write_text(json.dumps(points,ensure_ascii=False),'utf8')

def export(directory,points,cache):
    assert json.loads((cache/'poses.json').read_text('utf8'))==points
    proof=json.loads((directory/'verification.json').read_text('utf8'))
    assert len(points)==len({v['id'] for v in points}) and {v['ch'] for v in points}==set(BY_SECTOR)
    assert [m['name'] for m in proof['maps']]==[ch.name for ch in chapters.CHAPTERS]
    rows=[dict(v,ch=BY_SECTOR[v['ch']].number,map=BY_SECTOR[v['ch']].index,
               img=(cache/(v['id']+'.webp.txt')).read_text('ascii')) for v in points]
    db=dict(version=proof['version'],chapters=[s['title'] for s in proof['maps']],views=rows)
    html=SOURCE.read_text('utf8').replace('@@VIEWS@@',json.dumps(db,separators=(',',':'),ensure_ascii=False).replace('</','<\\/'))
    html=html.replace('@@MIB@@',str(round((directory/'preview.html').stat().st_size/2**20)))
    out=directory/'校园建筑巡览.html'
    out.write_text(html,'utf8')
    print('Published',out,len(rows),out.stat().st_size)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dir',nargs='?',type=Path,default=ROOT/'build/release120')
    cli.add_argument('--cache',type=Path,default=ROOT/'build/campus-tour')
    cli.add_argument('--reuse',action='store_true',help='repackage verified frames for layout-only changes')
    cli.add_argument('--capture-only',action='store_true')
    args=cli.parse_args()
    points=json.loads(VIEWS.read_text('utf8'))
    if not args.reuse:
        render(args.dir,points,args.cache)
    if not args.capture_only:
        export(args.dir,points,args.cache)

if __name__=='__main__':
    main()
