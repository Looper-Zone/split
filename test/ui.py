"""Clicks through the whole app in a browser. Run: python3 test/ui.py"""
import asyncio,sys,json,re
from playwright.async_api import async_playwright
F=(__import__('pathlib').Path(__file__).resolve().parent.parent/'preview.html').as_uri();SH='/tmp/ui'
import os;os.makedirs(SH,exist_ok=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();E=[]
    async def new(**k):
      c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,reduced_motion='reduce',timezone_id='Asia/Kolkata',has_touch=True,is_mobile=True,**k);g=await c.new_page();g.on('pageerror',lambda e:E.append(str(e)));g.on('console',lambda m:m.type=='error' and E.append(m.text));return g
    g=await new();await g.clock.install(time='2026-12-27T12:00:00+05:30')
    await g.add_init_script("window.OUT=[];window.Android={setBars(){},shareText(t){OUT.push(['text',t])},copy(t){OUT.push(['copy',t])},sharePng(n,b){OUT.push(['png',n,b])},openUpi(u){OUT.push(['upi',u]);return true},saveFile(n,t){OUT.push(['file',n,t])},LINK:'',link(){return this.LINK},linkDone(){this.LINK=''}}")
    await g.goto(F);await g.clock.resume();T=lambda s,**k:g.locator(s,**k)
    async def txt(s):return re.sub(r'\s+',' ',await T(s).first.inner_text())
    async def shot(n):await g.wait_for_timeout(120);await g.screenshot(path=f'{SH}/{n}.png')
    def ok(c,m):print(('ok   ' if c else 'FAIL ')+m);c or E.append(m)
    async def keys(s,a='n'):
      for k in s:await T(f'[data-{a}="{k}"]').click()
    # first run, new group
    await shot('01-first');await T('[data-first=beach]').click();await T('[data-gmake]').click();ok('Type your name' in await txt('#er'),'asks for my name');await T('#mn').fill('Arun');await T('[data-gmake]').click();ok('at least one friend' in await txt('#er'),'asks for a friend')
    await T('#gn').fill('Goa trip')
    for n in['Bala','Charan']:await T('#pn').fill(n);await T('#pn').press('Enter')
    await T('#pn').fill('bala');await T('[data-pa]').click();ok('already in' in await txt('#er'),'no double names');await T('#pn').fill('Deepak');await shot('02-new');await T('[data-gmake]').click();ok(await txt('#ttl')=='Goa trip' and await txt('#sum')=='4 people','group made, typed name counted')
    # spends
    await T('[data-add]').click();await T('[data-save]').click();ok('Type an amount' in await txt('#er'),'amount needed');await keys('4000');await T('[data-c=stay]').click();await T('#en').fill('Hotel');await shot('03-add');await T('[data-save]').click()
    async def spend(a,cat,who,name=''):
      await T('[data-add]').click();await keys(a);await T(f'[data-c={cat}]').click();await T('#en').fill(name);await T('[data-step2]').click();await T('.ppl button',has_text=who).click() if False else await g.locator('.ppl button',has_text=who).click();await T('[data-save]').click()
    await spend('2000','fuel','Bala');await spend('1200','food','Charan','Beach dinner');await shot('04-group')
    await T('[data-seg=settle]').click();ok('3 payments' in await txt('h2.sec') and [re.sub(r'\s+',' ',x) for x in await T('.pay .who p').all_inner_texts()]==['Deepak pays you','Charan pays you','Charan pays Bala'],'the three payments');await shot('05-settle')
    # edit: Deepak did not eat
    await T('[data-seg=spends]').click();await T('.row1',has_text='Beach dinner').click();await T('[data-step2]').click();await g.locator('label.sh',has_text='Deepak').click();await shot('06-step2');await T('[data-save]').click();ok('for 3 of 4' in await txt('.row1:has-text("Beach dinner")'),'edited, for 3 of 4')
    # amounts and shares
    await T('[data-add]').click();await keys('100');await T('[data-step2]').click();await T('[data-how=amts]').click();await T('[data-amt]').nth(0).fill('30');ok('₹70 still to give out' in await txt('#er'),'shows what is left');await T('[data-save]').click();ok(await g.evaluate('dlg.open'),'does not save wrong amounts');await T('[data-amt]').nth(1).fill('70');await shot('07-amounts');await T('[data-save]').click()
    await T('[data-add]').click();await keys('100');await T('[data-step2]').click();await T('[data-how=parts]').click();await T('[data-moreof]').nth(0).click();await T('[data-moreof]').nth(0).click();await T('[data-less]').nth(3).click();ok('₹60' in await txt('.sh'),'shares');await shot('08-shares');await T('[data-back]').click();await T('[data-save]').click()
    ok(await g.evaluate("Object.values(net(G())).reduce((a,b)=>a+b,0)")==0,'sum is zero')
    # delete needs two taps
    await T('.row1').first.click();await T('#dx').click();await T('#dx').click();n=await T('.row1').count();ok(n==4,'deleted '+str(n))
    # monthly
    await T('[data-add]').click();await keys('9000');await T('[data-c=rent]').click();await T('[data-step2]').click();await T('#ee').click();await T('[data-save]').click();ok('27 Jan' in await txt('[data-rep]'),'every month');await T('[data-rep]').click();await T('#dx').click();await T('#dx').click();ok(await T('[data-rep]').count()==0,'stopped');await T('.row1',has_text='Rent').click();await T('#dx').click();await T('#dx').click()
    # UPI
    await T('[data-seg=settle]').click();await T('.pay',has_text='pays you').first.locator('[data-qr]').click();await T('#uid').fill('bad id');await T('[data-upisave]').click();ok('name@bank' in await txt('#er'),'checks the UPI ID');await T('#uid').fill('arun@okbank');await T('[data-upisave]').click();ok(await T('.qr svg').count()==1,'QR');await shot('09-qr');await T('[data-copy]').click();ok((await g.evaluate('OUT.at(-1)'))==['copy','arun@okbank'],'copy');ok(await T('#toast').is_visible(),'message shows over the sheet');await T('[data-close]').click()
    # remind
    await T('[data-remind]').first.click()
    for t in['polite','funny','tanglish']:await T(f'[data-tone={t}]').click();print('    ',(await T('.talk p').inner_text()).replace('\n',' / '))
    await shot('10-remind');await T('[data-sendmsg]').click();ok('UPI: arun@okbank' in (await g.evaluate('OUT.at(-1)[1]')),'message with UPI ID');await g.evaluate('closeD()')
    # part payment, paid, undo
    await T('[data-part]').click();await T('[data-pf]',has_text='Deepak').click();await T('[data-pt]',has_text='You').click();await T('#pa').fill('500');await shot('11-part');await T('[data-psave]').click();ok('Deepak paid you' in await txt('.row1:has([data-undo])'),'part payment')
    while await T('[data-paid]').count():await T('[data-paid]').first.click()
    ok('Everyone is even' in await txt('.empty h2'),'all settled');await shot('12-done');await T('[data-undo]').first.click();ok(await T('.pay').count()==1,'undo')
    # story
    await T('[data-story]').click();await g.wait_for_timeout(500);await shot('13-story');await T('[data-kind=awards]').click();await T('[data-k="4"]').click();await g.wait_for_timeout(500);await shot('14-awards');await T('[data-pic]').click();await g.wait_for_timeout(600);o=await g.evaluate('OUT.at(-1)');import base64;open(SH+'/story.png','wb').write(base64.b64decode(o[2]));ok(o[0]=='png' and o[1]=='Goa trip.png','picture shared');await T('[data-kind=trip]').click();await T('#hd').check();await g.wait_for_timeout(500);await shot('15-hide');await g.evaluate('closeD()')
    # pool
    await T('[data-seg=pool]').click();await shot('16-nopool');await T('[data-newpool]').click();await T('[data-pv="1000"]').click();await T('[data-pb]',has_text='Bala').click();await shot('17-pool');await T('[data-pgo]').click();ok('₹4,000 left' in await txt('[data-poolset]'),'pool');await T('[data-add]').click();await keys('600');await T('[data-step2]').click();await T('[data-by="0"]').click();await T('[data-save]').click();await T('[data-seg=pool]').click();ok('₹3,400 left' in await txt('[data-poolset]'),'spent from the pool');await shot('18-pool2');await T('[data-poolset]').click();await T('#pm').fill('250');await T('[data-padd]').click();ok('₹4,400 left' in await txt('[data-poolset]'),'top up');await T('[data-put]').first.click();await T('#pi').fill('0');await T('[data-putsave]').click();ok('₹3,150 left' in await txt('[data-poolset]'),'changed one person')
    # share, then a friend on another phone
    await T('[data-share]').click();await shot('19-share');await T('[data-sendlink]').click();msg=await g.evaluate('OUT.at(-1)[1]');print('     message:',msg.split('#')[0].replace('\n',' / '),len(msg));await T('[data-csv]').click();print('     csv:',(await g.evaluate('OUT.at(-1)[2]')).split('\r\n')[:2]);await g.evaluate('closeD()')
    f=await new(user_agent='Mozilla/5.0 (Linux; Android 14) Chrome/120');link=re.search(r'#\S+',msg)[0];await f.goto(F+link);await f.wait_for_timeout(300);await f.screenshot(path=SH+'/20-who.png');await f.locator('[data-iam]',has_text='Deepak').click();await f.wait_for_timeout(200);await f.screenshot(path=SH+'/21-friend.png');ok(await f.evaluate("location.hash")=='' and await f.evaluate('S.me.name')=='Deepak','friend is Deepak, link gone from the address')
    a=await g.evaluate("JSON.stringify(settle(G()).map(x=>[real(G(),x.from),real(G(),x.to),x.amt]))");ok(a==await f.evaluate("JSON.stringify(settle(G()).map(x=>[real(G(),x.from),real(G(),x.to),x.amt]))"),'friend sees the same payments '+a);ok(await f.evaluate("P(G(),settle(G())[0].to)&&G().people.map(p=>p.upi).join()")==',,,'.replace(',','arun@okbank,',1),'only my UPI ID came along')
    # friend adds a spend and sends it back; I add one too
    await f.locator('[data-add]').click()
    for k in'350':await f.locator(f'[data-n="{k}"]').click()
    await f.locator('#en').fill('Auto');await f.locator('[data-save]').click();back=await f.evaluate('shareLink(G())')
    await T('[data-add]').click();await keys('90');await T('#en').fill('Water');await T('[data-save]').click();await T('#back').click();await T('[data-paste]').click();await T('#pl').fill('Check this\n'+back[:-9]);await T('[data-openlink]').click();ok('missing' in await txt('#er'),'cut link is explained');await T('#pl').fill('hi there');await T('[data-openlink]').click();ok('no Split link' in await txt('#er'),'no link is explained');await T('#pl').fill('Check this\n'+back+' ok');await shot('22-paste');await T('[data-openlink]').click();ok('1 change from Deepak' in await txt('#dlg'),'merged');await shot('23-merged');await T('[data-close]').click();t=await T('.row1 b').all_inner_texts();ok('Auto' in t and 'Water' in t,'both spends are there')
    await g.evaluate(f"lzLink({json.dumps(back)})");ok('already have' in await txt('#toast'),'same link twice')
    # a link through the Android app stays until it is used, also when the phone starts the screen again
    h=await new();await h.add_init_script("window.Android={setBars(){},link(){return localStorage.L||''},linkDone(){localStorage.L=''}}");await h.goto(F);await h.evaluate('l=>{localStorage.L=l}','https://looper-zone.github.io/split/app/'+link);await h.reload();ok(await h.locator('[data-iam]').count()==4,'link from another app');await h.reload();ok(await h.locator('[data-iam]').count()==4,'still there after a restart');await h.locator('[data-iam]',has_text='Bala').click();ok(await h.evaluate('localStorage.L')=='' and await h.locator('.pay').count()>0,'link used once');await h.evaluate("localStorage.L='https://looper-zone.github.io/split/app/#s1AQ'");await h.reload();ok('missing' in await h.locator('#toast').inner_text() and await h.evaluate('localStorage.L')=='','a broken link is explained and dropped')
    # edit group and person
    await T('#menu').click();await shot('24-edit');await T('#eg').fill('Goa 2026');await T('#np').fill('Meena');await T('[data-npadd]').click();ok(await txt('#sum')=='5 people','added a friend');await T('[data-pe]',has_text='Charan').click();await T('#en1').fill('Charan K');await T('#en3').check();await shot('25-person');await T('[data-psv]').click();ok('Moved out' in await txt('[data-pe]:has-text("Charan K")'),'moved out');await T('[data-pe]',has_text='Meena').click();await T('#dx').click();await T('#dx').click();ok(await txt('#sum')=='4 people','removed again');await T('.act [data-close]').click();ok(await txt('#ttl')=='Goa 2026','new name');await T('[data-add]').click();ok('for 3 of 4' in await txt('#sm'),'the one who moved out is not picked');await g.evaluate('closeD()')
    # home, quick split, wheel, friends, settings
    await T('#back').click();await shot('26-home');await T('[data-quick]').click();await keys('125','qn');ok(await txt('#qe')=='₹31.25','quick split');await T('#qu').check();ok('₹32' in await txt('#qe') and '₹3 extra' in await txt('#qx'),'no paise');await shot('27-quick');await T('[data-qsend]').click();print('    ',(await g.evaluate('OUT.at(-1)[1]')).replace('\n',' / '));await T('[data-qgroup]').click();await T('[data-into]').click();ok(await txt('#av')=='₹125','into a group');await g.evaluate('closeD()');await T('#back').click()
    await T('[data-wheel]').click();await shot('28-wheel');await T('[data-wx]').nth(1).click();await T('[data-spin]').click();await g.wait_for_timeout(300);w=await txt('#wr');ok('today!' in w and 'Bala' not in w,'wheel: '+w);await shot('29-wheel2');await T('[data-wspend]').click();ok('paid' in await txt('#sm'),'spend from the wheel: '+await txt('#sm'));await g.evaluate('closeD()');await T('#back').click()
    r=await g.evaluate("""()=>{const c={};wheel();const n=onWheel();for(let i=0;i<4000;i++){const w=SPLIT.rnd(n.length);c[w]=(c[w]||0)+1}closeD();return c}""");ok(all(v>850 for v in r.values()),'wheel is fair '+str(r))
    r=await g.evaluate("""()=>{wheel();let bad=0;const l=onWheel();for(let i=0;i<60;i++){Wh.busy=false;const o=setTimeout;let f;window.setTimeout=(h)=>{f=h;return 0};doSpin();window.setTimeout=o;const A=360/l.length,at=((360-Wh.rot%360)%360)/A|0;f();if(at!==Wh.win)bad++}closeD();return bad}""");ok(r==0,'the arrow points at the name it says')
    await T('[data-tab=friends]').click();await shot('30-friends');await T('#menu').click();await shot('31-settings');ok(await T('#su').input_value()=='arun@okbank','my UPI ID in settings');ok(await T('a[href*="split/?v=1.0"]').count()==1,'check for a new version')
    # backup and restore
    await T('#bs').click();bk=await g.evaluate('OUT.at(-1)[2]');before=await g.evaluate('JSON.stringify(S.groups)');await g.evaluate("S.groups=[];save()");await T('#file').set_input_files({'name':'b.json','mimeType':'application/json','buffer':bk.encode()});await g.wait_for_timeout(200);ok(await g.evaluate('JSON.stringify(S.groups)')==before,'backup and restore');await T('#file').set_input_files({'name':'b.json','mimeType':'application/json','buffer':b'{"app":"money","entries":[]}'});await g.wait_for_timeout(200);ok('not a Split backup' in await txt('#toast'),"another app's backup is refused")
    # reload keeps everything, update card after 60 days, what is new
    await g.reload();ok(await g.evaluate('JSON.stringify(S.groups)')==before,'saved after closing');await g.evaluate("S.set.upd='2026-12-01';save();render()");ok(await T('.up').count()==1,'asks to look for a new version');await shot('32-update');await T('button[data-upx]').click();await g.wait_for_timeout(400);ok(await T('.up').count()==0 and await g.evaluate('S.set.upd')=='2027-02-25','not again for 60 days')
    # nasty names stay text
    await g.evaluate("""()=>{const g=SPLIT.clean({id:'evil1',u:1,name:'<img src=x onerror=E1()>',icon:'x',me:1,people:[{id:1,u:1,name:'<b>A</b>'},{id:2,u:1,name:'"><i>'}],spends:[{id:5,u:1,title:'<script>x</script>',cat:'zz',amt:500,by:1,date:'2026-12-20',mode:'even',w:{1:1,2:1}}],pays:[],reps:[]});S.groups.unshift(g);save();render()}""");await T('.gc').first.click();ok(await T('#view img,#view script,#view i:not(.lz-paper)').count()==0,'names are shown as text')
    for s in['settle','pool']:await T(f'[data-seg={s}]').click()
    # dark, small phone, wide screen
    await g.evaluate("S.set.look='dark';paint();openG(S.groups[1].id,'settle')");await shot('33-dark');await g.set_viewport_size({'width':320,'height':568});await g.evaluate("entry()");await shot('34-small');ok(await g.evaluate("dlg.scrollWidth<=dlg.clientWidth&&document.documentElement.scrollWidth<=320"),'fits a small phone');ok(await T('[data-save]').is_visible(),'Save stays in view');await g.evaluate("closeD();go('groups')");ok(await g.evaluate("document.documentElement.scrollWidth<=320"),'home fits too')
    print('ERRORS',E);await b.close();sys.exit(1 if E else 0)
asyncio.run(main())
