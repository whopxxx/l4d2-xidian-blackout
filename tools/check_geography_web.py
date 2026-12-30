"""Exercise the offline site index, camera deep links, and entry names."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]

def check(folder):
    errors=[]
    with sync_playwright() as pl:
        browser=pl.chromium.launch(channel='msedge',headless=True,args=['--enable-unsafe-swiftshader'])
        page=browser.new_page(viewport={'width':1280,'height':806})
        page.set_default_timeout(12000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((folder/'全校楼位核对.html').as_uri(),timeout=30000)
        page.wait_for_function("back.naturalWidth&&frame===0")
        assert page.locator('.entry').count()==156
        assert page.evaluate("S.gis_names===131&&S.labelled_places===129&&S.compiled===places.filter(r=>r.cuts.length).length&&S.compiled>=132&&S.order_pairs>=302")
        assert page.evaluate("!north&&db.roads.length===547&&db.roads.length===S.roads&&db.chapters.length===7")
        assert page.evaluate("""()=>{
            const links=db.roads.filter(r=>r.name==='C区24号楼入户道');
            return links.length===1&&links[0].kind==='path'&&links[0].points.length===3&&links[0].width===3.2;
        }""")
        points=page.evaluate("places.map(r=>[r.id,r.name,r.xy,r.cam])")
        page.locator('#q').fill('B区13号楼')
        page.locator('#q').press('Enter')
        assert page.evaluate("selected.id===74 && !selected.cuts.length")
        assert '仅全校漫游' in page.locator('#back').locator('..').locator('..').inner_text()
        for q,ident in [('707',15),('肥嘟嘟',15),('海棠5',4),('5号续建楼',30),('老综',25),('快递站',25),
                        ('西门游泳池',51),('终南游泳馆',131),('远望谷',129),('校医院',26),
                        ('钟楼',55),('E 楼首层穿厅',154),('E 楼东穿堂',155),('网安大楼',133)]:
            page.locator('#q').fill(q)
            page.locator('#q').press('Enter')
            assert page.evaluate('selected.id')==ident, (q,ident,page.evaluate('selected.name'))
            assert page.locator('#bird').get_attribute('href')=='preview.html#geo'+str(ident)
        page.locator('#reset').click()
        page.locator('#up').click()
        page.locator('#road').click()
        assert page.locator('#legend').is_visible()
        assert page.evaluate("north&&withRoads")
        assert page.evaluate("""()=>{
          const zero=proj(0,0),x=proj(1,0),y=proj(0,1);
          return x[0]>zero[0]&&y[1]<zero[1]&&Math.abs(x[1])+Math.abs(y[0])<1e-8
        }""")
        page.locator('#gis').click()
        assert page.evaluate("!north&&proj(0,1)[0]>0&&proj(0,1)[1]<0&&proj(1,0)[1]>0")
        for n in range(1,8):
            page.locator('#ch').select_option(str(n))
            assert page.evaluate("n=>active.n===n&&matches.length>0&&matches.every(r=>r.cuts.includes(n))",n)
        page.locator('#reset').click()
        page.locator('#q').fill('安全屋')
        assert page.locator('.entry').count()==6
        for n,site in enumerate((131,64,18,37,40,30),1):
            page.locator('.entry[data-site="'+str(site)+'"]').click()
            assert page.locator('#room').get_attribute('href')=='安全屋巡览.html#'+str(n)+'-0'
            page.locator('#doors').click()
            page.wait_for_function('frame===0')
            assert page.evaluate("""n=>{
              const room=selected.bay,p=room.doors.map(xy);
              return room.n===n && chapters[n-1].finish===selected.id&&
                chapters[n].start===selected.id && p.every(([x,y])=>x>0&&x<W&&y>0&&y<H&&pick(x,y)===selected);
            }""",n),n
        page.locator('#reset').click()
        page.locator('#ch').select_option('4')
        page.locator('.entry[data-site="154"]').click()
        assert page.locator('#info a').nth(1).get_attribute('href')=='preview.html#p53'
        page.wait_for_function("frame===0")
        assert page.evaluate("pick(...xy(selected.xy))?.id") == 154
        page.locator('#reset').click()
        page.locator('#about').click()
        assert page.locator('#why').is_visible()
        page.keyboard.press('Escape')
        assert not page.locator('#why').is_visible()
        for w,h in [(390,844),(320,670),(820,690),(1280,780),(1920,1080)]:
            page.set_viewport_size(dict(width=w,height=h))
            page.wait_for_function('W===field.clientWidth&&H===field.clientHeight&&frame===0')
            assert page.evaluate("""()=>{
              const right=document.querySelector("aside").getBoundingClientRect().right;
              return document.documentElement.scrollWidth<=innerWidth &&
               ["q","ch","part"].every(k=>$(k).getBoundingClientRect().right<=right+.2) &&
               $("map").getBoundingClientRect().height>200
            }"""),w
        page.goto((folder/'preview.html').as_uri()+'#geo15',timeout=90000)
        page.wait_for_function("typeof ready!=='undefined'&&ready&&!busy",timeout=90000)
        result=page.evaluate("""rows=>{
           if(rows.length!==db.survey.length)return false;
           for(const [id,name,[u,v],cam] of rows){
             const [title,x,y]=db.survey[id];
             if(name!==title||Math.abs(x-u*48)>.51||Math.abs(y-v*48)>.51)return false;
             if(cam&&db.places[+cam[0].slice(1)]?.[0]!==cam[1])return false;
           }
           return true
        }""",points)
        assert result,'3D bookmark differs from the landmark index'
        for ident in [15,55,129,133,35,154,24,26,124,119,47]:
            page.evaluate("i=>location.hash='geo'+i",ident)
            page.wait_for_function('i=>!busy&&mode===0&&player.fly&&resetPoint?.title===db.survey[i][0]',arg=ident,timeout=20000)
            assert page.evaluate("""i=>{
                const [title,x,y]=db.survey[i],p=player.at,[f]=basis(player.yaw,player.pitch);
                return $("task").textContent===title&&view.night===0&&
                   Math.abs((x-p[0])*f[1]-(y-p[1])*f[0])<.01&&p[2]>3000;
            }""",ident)
        page.evaluate("restart()")
        assert page.evaluate("player.fly&&resetPoint.title===db.survey[47][0]&&player.pitch<0")
        for id in (53,54):
            page.evaluate("i=>location.hash='p'+i",id)
            page.wait_for_function('i=>!busy&&!mode&&placeIndex===i&&!player.fly',arg=id)
            assert page.evaluate("ground(...player.at).clear"),id
        page.evaluate("location.hash='1'")
        page.wait_for_function("mode===1&&!busy&&!player.fly")
        assert not errors,errors
        browser.close()
    print('OK',len(points),'sites, 7 chapters, 6 checkpoint links, 12 door positions, 5 viewport widths, 11 aerial views, 2 passages, chapter 1')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dir',nargs='?',type=Path,default=ROOT/'build/release120')
    check(cli.parse_args().dir.resolve())
