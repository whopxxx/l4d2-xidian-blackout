from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from xdu.chapters import IDS
dir=Path('build/review97/atlas');dir.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pp:
 browser=pp.chromium.launch(channel='msedge',headless=True)
 page=browser.new_page(viewport={'width':1384,'height':865})
 errors=[]
 page.on('pageerror',lambda err: errors.append(str(err)))
 folder=Path(sys.argv[1] if len(sys.argv)>1 else 'build/release120').resolve()
 page.goto((folder/'路线与地标对照.html').as_uri())
 page.wait_for_function("typeof ready!=='undefined'&&ready&&document.querySelector('#pic').naturalWidth>0",timeout=6000)
 print(page.title(),page.locator('#title').text_content())
 pts=0
 assert page.evaluate("db.ch.map(r=>r.n)")==list(IDS)
 for number,k in enumerate(IDS,1):
  page.select_option('#sel',str(k))
  page.evaluate("document.querySelector('#pic').decode()")
  assert page.evaluate("s.n")==k
  assert page.locator('#number').text_content()==f'第 {number:02d} 章　/　{len(IDS)}'
  assert page.evaluate("s.sights.length>0")
  if k in (9,11):
   names=page.evaluate("s.sights.map(a=>a.id)")
   assert set(('class','lib') if k==9 else ('rig','ward'))<=set(names)
  for i in range(page.evaluate("s.sights.length")):
   assert page.evaluate("document.querySelector('#pic').naturalWidth")==1440
   assert page.evaluate("document.querySelector('#enter').href.endsWith('#'+s.n+'-view-'+s.sights[view].id)")
   assert page.evaluate("()=>{let [x,y]=pixel(s.sights[view].pt);return x>=0&&x<=w&&y>=0&&y<=h}")
   pts+=1
   page.evaluate("picture(view+1)")
   page.evaluate("document.querySelector('#pic').decode()")
  if k in (4,9,11,14,15):
   if k==11:page.locator('#forward').click()
   if k==9:page.locator('#sheet').check()
   page.screenshot(path=str(dir/f'map{k}.jpg'),quality=86,full_page=True)
   if k==9:page.locator('#sheet').uncheck()
 for old,expected in [(2,1),(3,4),(6,5),(7,9),(8,9),(10,11),(12,11),(13,14)]:
  page.evaluate("n=>location.hash='#'+n",old)
  page.wait_for_function("n=>s.n===n",arg=expected)
  page.locator('#prev').click()
  assert page.evaluate('s.n')==IDS[IDS.index(expected)-1]
  page.locator('#next').click()
  assert page.evaluate('s.n')==expected
 page.select_option('#sel','15');page.locator('#next').click()
 assert page.evaluate("s.n") == 1
 page.locator('#prev').click()
 assert page.evaluate("s.n") == 15
 for k in IDS:
  page.select_option('#sel',str(k))
  levels=page.evaluate("Array.from(document.querySelector('#level').options).map(z=>z.value)")
  if k in (1,4,5,9,11): assert all(int(z)<=1 for z in levels),(k,levels)
  if k==14:assert "7" in levels and "2" in levels
  for level in levels:
   if level=='0':continue
   page.select_option('#level',level)
   msg=page.locator('#marker').text_content()
   assert page.evaluate("""()=>{let k=+$('level').value;
    return s.sights.some(q=>floorOf(q.z)===k)||[...s.finds,...s.cans,...s.goals].some(q=>floorOf(q[2])===k)||
      [s.fast,s.draw].some(ps=>ps.some((p,i)=>i&&floorOf(ps[i-1][2])===k&&floorOf(p[2])===k))
   }"""),(k,level,msg)
   if k==14 and level=='7':
    page.screenshot(path=str(dir/'upstairs.jpg'),quality=86,full_page=True)
    assert page.evaluate("pins.length")==1
 assert page.evaluate('db.ch.reduce((n,s)=>n+s.finds.length,0)')==17
 page.select_option('#sel','4');page.locator('#finds').check()
 assert page.evaluate('pins.some(q=>q.title.includes("车内"))&&pins.some(q=>q.title.includes("室内"))')
 page.locator('#finds').uncheck()
 page.select_option('#sel','4')
 page.locator('[data-mode=fast]').click()
 assert not page.locator('#long').is_visible()
 assert page.locator('#fences').is_disabled() and not page.locator('#net').is_visible()
 page.select_option('#sel', '9')
 assert page.locator('#fences').is_enabled() and page.locator('#net').is_visible()
 page.locator('#fences').uncheck()
 assert not page.locator('#net').is_visible()
 page.locator('#fences').check()
 page.locator('[data-mode=draw]').click()
 assert not page.locator('#quick').is_visible()
 page.locator('#plus').click()
 assert page.evaluate("scale>fit")
 page.locator('#home').click()
 page.locator('[data-mode=all]').click()
 page.set_viewport_size({'width':390,'height':844})
 page.select_option('#sel','4')
 page.wait_for_function('w<390')
 for k in IDS:
  page.select_option('#sel',str(k))
  assert page.evaluate("document.documentElement.scrollWidth<=390")
  if k in (9,14):page.screenshot(path=str(dir/f'mobile{k}.jpg'),quality=86,full_page=True)
 gallery=folder/'校园建筑巡览.html'
 if gallery.exists():
  page.goto(gallery.as_uri())
  assert page.evaluate('rows.length')==pts
  for number,k in enumerate(IDS,1):
   page.select_option('#select',str(number))
   assert page.evaluate('rows[current].map')==k
   assert page.evaluate("document.querySelector('#route').hash")=='#'+str(k)
   assert page.evaluate("document.querySelector('#enter').hash==='#'+rows[current].map+'-view-'+rows[current].id")
 print('Checked',pts,'sights and all',len(IDS),'chapters and modes. Errors',errors)
 assert not errors
 browser.close()
