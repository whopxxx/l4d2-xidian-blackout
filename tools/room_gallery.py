"""Capture and check the 18 checkpoint views in the local playable preview.

No Steam, third-party imagery, or remote services. A changelevel has two
separate compiled sectors. Use the outgoing and incoming sector respectively.
"""
import argparse
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from xdu.shelter import ARSENAL
from xdu.chapters import CHAPTERS, IDS

from room_sites import ROOMS, SITE_IDS

NAMES=dict(smg='冲锋枪',smg_silenced='消音冲锋枪',pumpshotgun='泵动霰弹枪',
    shotgun_chrome='镀铬霰弹枪',hunting_rifle='猎枪',rifle='M16',
    autoshotgun='自动霰弹枪',rifle_ak47='AK-47',shotgun_spas='战斗霰弹枪',
    sniper_military='军用狙击步枪',rifle_desert='三连发步枪',
    sniper_scout='Scout',rifle_sg552='SG 552',sniper_awp='AWP',
    pistol='手枪',pistol_magnum='马格南',crowbar='撬棍',tonfa='警棍',
    fireaxe='消防斧',machete='砍刀',cricket_bat='板球棒',frying_pan='平底锅',
    katana='武士刀',golfclub='高尔夫球杆')
VIEWS=('porch','inside','landing')
CHECK="""async ([n,k])=>{
  const key='#'+n+'-'+k, v=routeByIndex.get(n).roomViews[k];
  if(!v) throw Error('Missing room view '+key);
  location.hash=key;
  const end=performance.now()+20000;
  while(performance.now()<end){
    await new Promise(ok=>setTimeout(ok,45));
    if(busy||mode!==n||Math.abs(player.yaw/rad-v[3])>.05||Math.abs(player.pitch/rad-v[4])>.05)continue;
    const [x,y,z]=player.at, q=ground(x,y,z);
    if(!q.clear||Math.abs(q.floor-z)>.3||Math.hypot(x-v[0],y-v[1])>1.5||Math.abs(v[2]-z)>8)
      throw Error('Unsafe pose '+key+' '+JSON.stringify([v,player.at,q]));
    if(view.night!==v[5]||view.torch||player.fly)throw Error('Incorrect camera '+key);
    const hud=$('hud').hidden,shade=$('shade').hidden;
    $('hud').hidden=$('shade').hidden=true;
    draw();
    const data=$('world').toDataURL('image/webp',.92);
    $('hud').hidden=hud;$('shade').hidden=shade;
    if(view.gl.getError()||data.length<6000)throw Error('Blank view '+key);
    return {link:'preview.html'+key,at:[x,y,z],img:data};
  }
  throw Error('Missing deep link '+key+' '+JSON.stringify([v,player.at,mode,player.yaw/rad]));
}"""


def record(directory,cache):
    cache.mkdir(exist_ok=True,parents=True)
    errors=[]
    poses=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='msedge',headless=True,args=['--enable-unsafe-swiftshader'])
        page=b.new_page(viewport={'width':1440,'height':810},device_scale_factor=1)
        page.on('pageerror',lambda ex:errors.append(str(ex)))
        page.goto((directory/'preview.html').resolve().as_uri()+'#1',timeout=90000)
        page.wait_for_function('typeof ready!=="undefined"&&ready&&!busy',timeout=90000)
        for ch in CHAPTERS:
            n=ch.index
            for i,k in enumerate(VIEWS):
                room=ch.number-int(i==2)
                if not 1<=room<len(IDS):continue
                try:
                    data=page.evaluate(CHECK,[n,k])
                    (cache/f'{room:02}-{i}.json').write_text(json.dumps(data),'ascii')
                    poses.append((room,k,data['at']))
                except Exception as e:
                    errors.append(str(e))
                    print('FAIL',n,k,str(e)[:300],flush=True)
            print('chapter',n,'checked',len(poses),flush=True)
        b.close()
    assert not errors,errors
    assert len(poses)==3*(len(IDS)-1)
    (cache/'poses.json').write_text(json.dumps(poses),'ascii')


def publish(directory,cache):
    manifest=json.loads((directory/'verification.json').read_text('utf8'))
    assert len(ROOMS)==len(ARSENAL)==14
    data=[]
    for n,ch in enumerate(CHAPTERS[:-1],1):
        index=ch.outlet-1
        host,wing,title,desc=ROOMS[index]
        supply=ARSENAL[index]
        group=[json.loads((cache/f'{n:02}-{i}.json').read_text('ascii')) for i in range(3)]
        assert [v['link'] for v in group]==[f'preview.html#{IDS[n-1+int(k=="landing")]}-{k}' for k in VIEWS]
        data.append(dict(host=host,wing=wing,title=title,desc=desc,site=SITE_IDS[index],map=ch.index,
                         weapons=[NAMES[k] for k in supply],views=group,
                         next=manifest['maps'][n]['title']))
    html=Path(__file__).with_suffix('.html').read_text('utf8')
    js=json.dumps(data,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
    dest=directory/'安全屋巡览.html'
    dest.write_text(html.replace('@@ROOMS@@',js).replace('@@VERSION@@',manifest['version']),'utf8')
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='msedge',headless=True)
        page=b.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(dest.resolve().as_uri()+'#5-1')
        for w,h in ((1460,900),(1032,768),(390,833),(320,620)):
            page.set_viewport_size(dict(width=w,height=h))
            page.evaluate("""async ()=>{await document.fonts.ready;await document.querySelector('#still').decode()}""")
            assert page.evaluate('document.body.scrollWidth<=innerWidth+1'),w
            page.locator('#tabs button').nth(2).click()
            assert page.locator('#walk').get_attribute('href')=='preview.html#14-landing'
            page.keyboard.press('ArrowRight')
            assert page.locator('#walk').get_attribute('href')=='preview.html#15-landing'
            page.keyboard.press('ArrowLeft')
            page.screenshot(path=str(cache/f'layout-{w}.png'),full_page=True)
        for i,site in enumerate(row["site"] for row in data):
            page.locator('#rooms button').nth(i).evaluate('(button)=>button.click()')
            assert page.locator('#site').get_attribute('href')=='全校楼位核对.html#s'+str(site)
        page.locator('#compare').click()
        page.wait_for_selector('#all:visible')
        assert page.locator('#strips article').count()==len(data)
        assert page.locator('#strips .shot').count()==3*len(data)
        assert page.evaluate("""()=>Array.from(document.querySelectorAll('#strips .shot'))
          .every((a,i)=>a.hash==='#'+(1+Math.floor(i/3))+'-'+i%3)""")
        for w,h in ((1460,900),(1080,740),(620,790),(390,833),(320,620)):
            page.set_viewport_size(dict(width=w,height=h))
            page.locator('#backtop').click()
            page.wait_for_function("scrollY===0")
            page.evaluate("""async ()=>{await Promise.all([...document.querySelectorAll('#strips img')]
              .slice(0,12).map(im=>{im.loading='eager';return im.decode()}))}""")
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),w
            page.screenshot(path=str(cache/f'compare-{w}.png'))
        for pos,expected in [(11,'preview.html#11-landing'),(1,'preview.html#1-inside')]:
            page.locator('#strips .shot').nth(pos).click()
            page.wait_for_selector('#single:visible')
            assert page.locator('#walk').get_attribute('href')==expected
            assert page.evaluate('scrollY===0')
            page.locator('#compare').click()
            page.wait_for_selector('#all:visible')
        page.keyboard.press('Escape')
        page.wait_for_selector('#single:visible')
        assert page.locator('#walk').get_attribute('href')=='preview.html#1-inside'
        assert not errors,errors
        b.close()
    print('OK 6 rooms, 18 first-person links, 4 viewport widths',dest,dest.stat().st_size)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',nargs='?',type=Path,default=ROOT/'build/release120')
    parser.add_argument('--cache',type=Path,default=ROOT/'build/room-gallery')
    parser.add_argument('--reuse',action='store_true')
    args=parser.parse_args()
    if not args.reuse:record(args.directory,args.cache)
    publish(args.directory,args.cache)


if __name__=='__main__':main()
