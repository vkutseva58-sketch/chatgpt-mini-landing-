from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
import shutil, tempfile
ROOT=Path(__file__).resolve().parents[1]
SHOTS=Path(tempfile.mkdtemp(prefix='bridge-trials-'))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);errors=[]
 def route(r):
  f=ROOT/urlparse(r.request.url).path.lstrip('/');r.fulfill(path=str(f)) if f.is_file() else r.fulfill(status=200,body='')
 def setup(w=390,h=844):
  page=b.new_page(viewport={'width':w,'height':h},has_touch=True);page.add_init_script('window.requestAnimationFrame=()=>0');page.on('pageerror',lambda e:errors.append(str(e)));page.route('**/*',route);page.goto('http://localhost/mist-bridge.html');return page
 def build(page,material='steel',upper=False):
  page.evaluate('bridgeTest.reset(true)')
  page.evaluate('''m=>{const t=bridgeTest;t.addMember(7,13,'road');for(let i=0;i<6;i++){t.addMember(14+i,15+i,m);t.addMember(7+i,15+i,m)}for(let i=1;i<6;i++)t.addMember(7+i,14+i,m)}''',material)
  if upper:page.evaluate("for(let i=0;i<6;i++){bridgeTest.addMember(i,i+1,'steel');bridgeTest.addMember(i,8+i,'steel')}for(let i=1;i<6;i++)bridgeTest.addMember(i,7+i,'steel')")
 def weather(page,on):
  if page.evaluate('bridgeTest.state().storm')!=on:page.click('#weather')
 page=setup()
 for level in range(3):
  page.select_option('#route',str(level));build(page,upper=level==1)
  for trial in range(3):
   page.click(f'[data-trial="{trial}"]')
   for storm in [False,True]:
    weather(page,storm);page.click('#run');page.evaluate('for(let i=0;i<2600;i++)bridgeTest.tick(1/60)');assert page.evaluate('bridgeTest.state().mode')=='won',(level,trial,storm);assert page.evaluate('bridgeTest.state().x>bridgeTest.state().gorge.right+bridgeTest.tailClearance()');page.click('#retry')
 print('PASS all 18 route / trial / weather combinations',flush=True)
 page.select_option('#route','0');build(page,'wood');weather(page,False)
 for trial,expected in enumerate(['won','won','lost']):
  page.click(f'[data-trial="{trial}"]');page.click('#run');page.evaluate('for(let i=0;i<2600;i++)bridgeTest.tick(1/60)');assert page.evaluate('bridgeTest.state().mode')==expected;page.click('#retry' if expected=='won' else '#continue')
 print('PASS same wood bridge supports trolley and passenger but fails freight',flush=True);page.close()
 for w,h in [(360,800),(390,844),(430,932),(844,390),(1440,900)]:
  page=setup(w,h);build(page);weather(page,False);design=page.evaluate('bridgeTest.designKey()');spent=page.evaluate('bridgeTest.state().spent');previous=0
  for trial in range(3):
   assert page.evaluate('bridgeTest.state().trial')==trial
   load=page.evaluate('bridgeTest.trainLoads(700).reduce((a,b)=>a+b,0)');assert load>previous;previous=load
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   for sel in ['#run','[data-trial="0"]','[data-trial="1"]','[data-trial="2"]','[data-material="node"]']:
    box=page.locator(sel).bounding_box();assert box['x']>=0 and box['x']+box['width']<=w+1 and box['y']+box['height']<=h+1,(w,sel,box)
   page.click('#run');assert page.locator('#weather').is_disabled();assert page.locator('[data-trial="1"]').is_disabled()
   page.click('#pause');before=page.evaluate('bridgeTest.state().x');page.evaluate('for(let i=0;i<60;i++)bridgeTest.tick(1/60)');assert page.evaluate('bridgeTest.state().x')==before;page.click('#continue')
   page.evaluate('for(let i=0;i<430;i++)bridgeTest.tick(1/60)');page.evaluate('bridgeTest.draw()');page.screenshot(path=str(SHOTS/f'{w}-{trial}.png'))
   page.evaluate('for(let i=0;i<2400;i++)bridgeTest.tick(1/60)');assert page.evaluate('bridgeTest.state().mode')=='won';assert page.evaluate('bridgeTest.trialRecord().design===bridgeTest.designKey()')
   if trial<2:
    page.click('#continue');assert page.evaluate('bridgeTest.designKey()')==design;assert page.evaluate('bridgeTest.state().spent')==spent
   else:page.click('#retry')
  page.click('#weather');assert page.evaluate('bridgeTest.trialRecord()') is None;page.click('#weather');assert page.evaluate('bridgeTest.trialRecord()') is not None
  page.evaluate('bridgeTest.deleteMember(0)');assert '✓' not in page.locator('[data-trial="2"] small').inner_text();page.click('#undo');assert '✓' in page.locator('[data-trial="2"] small').inner_text()
  saved=page.evaluate('localStorage.getItem("mistBridgeTrialsV1")');page.reload();assert page.evaluate('localStorage.getItem("mistBridgeTrialsV1")')==saved;assert 'Рекорд' in page.locator('[data-trial="2"] small').inner_text()
  weather(page,True)
  for trial,count in enumerate([1,3,5]):
   page.click(f'[data-trial="{trial}"]');page.evaluate("bridgeTest.reset(true);bridgeTest.addMember(7,13,'road')");page.click('#run');page.evaluate('for(let i=0;i<2600;i++)bridgeTest.tick(1/60)');assert page.evaluate('bridgeTest.state().mode')=='lost';assert page.evaluate('bridgeTest.state().wreck.length')==count;assert page.evaluate('bridgeTest.state().couplers.length')==count-1;assert page.evaluate('bridgeTest.state().wreck.every(car=>[car.rear,car.front].every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)))');page.evaluate('bridgeTest.draw()');page.click('#continue')
  print(w,h,'PASS progression, loads, pause, persistence, edits, falls, layout',flush=True);page.close()
 assert not errors,errors;b.close();print('Screenshots:',SHOTS,flush=True)
