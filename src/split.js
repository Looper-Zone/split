/* Split: the maths and the link. No screens here, so it can be tested on its own (test/split.test.js).
   Amounts are in paise (whole numbers), so every split adds up exactly.
   group: {id,u,name,icon,me,people:[{id,u,name,upi,out}],spends:[...],pays:[...],reps:[...],pool:{u,by,put}|null}
   spend: {id,u,del,title,cat,amt,by,date,mode,w}. by is a person's id, or 0 for the pool. mode: even, amts or parts. w: who shares, {person id: 1, paise or number of shares}.
   u is when a thing was last changed. Two copies of a group merge thing by thing: the later change wins. Deleted things stay as {id,u,del:1}, so a friend's copy learns about them. */
const SPLIT=(()=>{
const MAX=999999999,PEOPLE=25,CAT=['food','stay','car','fuel','tea','tick','shop','rent','bill','other','groc','gas'],ICON=['beach','home','tools-kitchen-2','briefcase','gift','motorbike','coffee','users'],MODE=['even','amts','parts'];
const T0=Date.UTC(2025,0,1)/1000,now=()=>Math.floor(Date.now()/1000-T0),stamp=x=>Math.max(now(),x&&x.u?x.u+1:0);
const rnd=n=>{const a=new Uint32Array(1);crypto.getRandomValues(a);return n?a[0]%n:a[0]||1};
const hash=s=>{let h=2166136261;for(const c of String(s)){h^=c.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0||1};
const dayNo=k=>{const[y,m,d]=k.split('-').map(Number);return Math.round(Date.UTC(y,m-1,d)/864e5)},noDay=n=>new Date(n*864e5).toISOString().slice(0,10);
const live=l=>l.filter(x=>!x.del),ids=o=>Object.keys(o).map(Number).sort((a,b)=>a-b);

/* what each person's part of a spend is. Left-over paise go round in turn, the same way on every phone */
function share(s){const o={},p=ids(s.w).filter(i=>s.w[i]>0);if(!p.length)return o;if(s.mode==='amts'){p.forEach(i=>o[i]=s.w[i]);return o}
 const w=p.map(i=>s.mode==='parts'?s.w[i]:1),sum=w.reduce((a,b)=>a+b,0);let left=s.amt;p.forEach((i,n)=>{o[i]=Math.floor(s.amt*w[n]/sum);left-=o[i]});for(let n=s.id%p.length;left>0;left--,n=(n+1)%p.length)o[p[n]]++;return o}
const adds=s=>Object.values(share(s)).reduce((a,b)=>a+b,0)===s.amt;
const put=g=>g.pool?Object.values(g.pool.put).reduce((a,b)=>a+b,0):0,poolLeft=g=>put(g)-live(g.spends).reduce((a,s)=>a+(s.by===0?s.amt:0),0),total=g=>live(g.spends).reduce((a,s)=>a+s.amt,0);
/* + gets money back, - has to give */
function net(g){const n={};g.people.forEach(p=>n[p.id]=0);for(const s of live(g.spends)){if(s.by)n[s.by]+=s.amt;const o=share(s);for(const i in o)n[i]-=o[i]}
 if(g.pool){for(const i in g.pool.put)n[i]+=g.pool.put[i];n[g.pool.by]-=poolLeft(g)}for(const x of live(g.pays)){n[x.from]+=x.amt;n[x.to]-=x.amt}return n}
/* the fewest payments: first find the most groups of people who are even among themselves, then settle inside each */
function settle(g){const n=net(g),p=ids(n).filter(i=>n[i]);let sets=[p];
 if(p.length>2&&p.length<=14){const N=1<<p.length,sum=new Array(N).fill(0),dp=new Int8Array(N),from=new Int8Array(N);for(let m=1;m<N;m++){const b=31-Math.clz32(m&-m);sum[m]=sum[m&(m-1)]+n[p[b]];dp[m]=-1;for(let i=0;i<p.length;i++)if(m>>i&1&&dp[m^(1<<i)]>dp[m]){dp[m]=dp[m^(1<<i)];from[m]=i}if(sum[m]===0)dp[m]++}
  sets=[];let cur=[];for(let m=N-1;m;m^=1<<from[m]){if(sum[m]===0&&cur.length){sets.push(cur);cur=[]}cur.push(p[from[m]])}if(cur.length)sets.push(cur)}
 const out=[];for(const s of sets){const v=s.map(i=>[i,n[i]]);for(;;){v.sort((a,b)=>b[1]-a[1]||a[0]-b[0]);const c=v[0],d=v[v.length-1];if(!c||c[1]<=0||d[1]>=0)break;const a=Math.min(c[1],-d[1]);out.push({from:d[0],to:c[0],amt:a});c[1]-=a;d[1]+=a}}
 return out.sort((a,b)=>b.amt-a.amt||a.from-b.from)}

/* every month spends: the id comes from the month, so two phones never add the same rent twice */
const nextOn=(k,day)=>{let[y,m]=k.split('-').map(Number);m++;if(m>12){m=1;y++}const last=new Date(Date.UTC(y,m,0)).getUTCDate();return`${y}-${String(m).padStart(2,'0')}-${String(Math.min(day,last)).padStart(2,'0')}`};
function roll(g,today){const got=[];for(const r of live(g.reps))for(let n=0;r.next<=today&&n<240;n++){const id=hash(r.id+r.next.slice(0,7));if(!g.spends.some(s=>s.id===id)){const w={};ids(r.w).forEach(i=>{const p=g.people.find(p=>p.id===i);if(p&&(!p.out||r.mode==='amts'))w[i]=r.w[i]});
  if(Object.keys(w).length){g.spends.push({id,u:Math.max(0,dayNo(r.next)*86400-T0),title:r.title,cat:r.cat,amt:r.amt,by:r.by,date:r.next,mode:r.mode,w});got.push(r.title)}}r.next=nextOn(r.next,r.day)}return got}

/* a group from a backup, a link or storage is checked piece by piece; anything odd is left out */
const text=(s,n)=>String(s??'').replace(/[\u0000-\u001f\u200e\u200f\u202a-\u202e\u2066-\u2069]/g,' ').trim().slice(0,n),int=(n,a,b)=>Number.isSafeInteger(n)&&n>=a&&n<=b,okDay=k=>typeof k==='string'&&/^\d{4}-\d\d-\d\d$/.test(k)&&k>'2000'&&k<'2200'&&!isNaN(dayNo(k))&&noDay(dayNo(k))===k;
const UPI=/^[A-Za-z0-9._-]{2,100}@[A-Za-z][A-Za-z0-9.-]{1,60}$/,okUpi=s=>UPI.test(s||'')?s:'';
function clean(g){if(!g||!Array.isArray(g.people))return null;const o={id:text(g.id,20).replace(/\W/g,''),u:int(g.u,0,2**32)?g.u:0,name:text(g.name,24)||'Group',icon:ICON.includes(g.icon)?g.icon:'users',me:0,people:[],spends:[],pays:[],reps:[],pool:null},U=x=>int(x.u,0,2**32)?x.u:0,seen=new Set;
 if(!o.id)return null;for(const p of g.people.slice(0,PEOPLE)){if(!p||!int(p.id,1,65535)||seen.has(p.id)||!text(p.name,14))continue;seen.add(p.id);o.people.push({id:p.id,u:U(p),name:text(p.name,14),upi:okUpi(p.upi),out:p.out?1:0})}
 if(!o.people.length)return null;if(seen.has(g.me))o.me=g.me;
 const wOk=s=>{const w={};for(const i in s.w||{})if(seen.has(+i)&&int(s.w[i],1,s.mode==='amts'?MAX:s.mode==='parts'?99:1))w[i]=s.w[i];return w},
 spend=(s,rep)=>{if(!s||!int(s.id,1,2**32))return null;if(s.del)return{id:s.id,u:U(s),del:1};if(!int(s.amt,1,MAX)||!(s.by===0||seen.has(s.by))||!okDay(rep?s.next:s.date)||!MODE.includes(s.mode))return null;const r={id:s.id,u:U(s),title:text(s.title,40),cat:CAT.includes(s.cat)?s.cat:'other',amt:s.amt,by:s.by,...(rep?{day:int(s.day,1,31)?s.day:1,next:s.next}:{date:s.date}),mode:s.mode,w:wOk(s)};return adds(r)?r:null},
 fill=(l,to,f)=>{const have=new Set;for(const x of(Array.isArray(l)?l:[]).slice(0,5000)){const r=f(x);if(r&&!have.has(r.id)){have.add(r.id);to.push(r)}}};
 const P=g.pool;if(P&&seen.has(P.by)){const q={};for(const i in P.put||{})if(seen.has(+i)&&int(P.put[i],1,MAX))q[i]=P.put[i];o.pool={u:U(P),by:P.by,put:q}}
 fill(g.spends,o.spends,s=>{const r=spend(s);return r&&r.by===0&&!o.pool?null:r});fill(g.reps,o.reps,s=>{const r=spend(s,true);return r&&r.by===0&&!o.pool?null:r});
 fill(g.pays,o.pays,x=>!x||!int(x.id,1,2**32)?null:x.del?{id:x.id,u:U(x),del:1}:int(x.amt,1,MAX)&&seen.has(x.from)&&seen.has(x.to)&&x.from!==x.to&&okDay(x.date)?{id:x.id,u:U(x),from:x.from,to:x.to,amt:x.amt,date:x.date}:null);return o}

/* a = the copy on this phone, b = the one that came in. Gives {g, news}: news is how many things are new or different */
function merge(a,b){const g=JSON.parse(JSON.stringify(a));let news=0;const later=(x,y)=>y.u>x.u||(y.u===x.u&&JSON.stringify({...y,upi:0,next:0})>JSON.stringify({...x,upi:0,next:0}));
 for(const k of['people','spends','pays','reps'])for(const y of b[k]){const i=g[k].findIndex(x=>x.id===y.id);if(i<0){g[k].push(y);if(!y.del)news++;continue}const x=g[k][i];
  if(later(x,y)){const upi=y.upi||x.upi;g[k][i]={...y};if(k==='people')g[k][i].upi=upi;news++}else if(k==='people'&&y.upi&&y.upi!==x.upi){x.upi=y.upi}else if(k==='reps'&&!x.del&&!y.del&&y.next>x.next)x.next=y.next}
 if(later({u:g.u,n:g.name,i:g.icon},{u:b.u,n:b.name,i:b.icon})){g.u=b.u;g.name=b.name;g.icon=b.icon;news++}if(b.pool&&(!g.pool||later(g.pool,b.pool))){g.pool=b.pool;news++}
 const c=clean(g);return{g:c,news}}

/* the link: a packed copy of the group in letters, digits, dots and dashes. Nothing is sent to a server; a browser keeps the part after # to itself */
const ABC='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.-';
const to64=b=>{let s='';for(let i=0;i<b.length;i+=3){const n=b[i]<<16|(b[i+1]||0)<<8|(b[i+2]||0);for(let k=0;k<Math.min(4,b.length-i+1);k++)s+=ABC[n>>18-6*k&63]}return s};
const from64=s=>{const b=[];for(let i=0;i<s.length;i+=4){let n=0;const q=s.slice(i,i+4);for(let k=0;k<4;k++){const v=k<q.length?ABC.indexOf(q[k]):0;if(v<0)throw 0;n=n<<6|v}for(let k=0;k<q.length-1;k++)b.push(n>>16-8*k&255)}return b};
const check=b=>{let x=1,y=0;for(const v of b){x=(x+v)%251;y=(y+x)%251}return[x,y]};
function pack(g,upis=[]){const b=[],v=n=>{while(n>127){b.push(n%128+128);n=Math.floor(n/128)}b.push(n)},str=s=>{const e=new TextEncoder().encode(s);v(e.length);b.push(...e)},ix=i=>g.people.findIndex(p=>p.id===i);
 const all=[g,...g.people,...g.spends,...g.pays,...g.reps,...(g.pool?[g.pool]:[])],U=Math.max(...all.map(x=>x.u||0)),D=Math.max(0,...[...live(g.spends),...live(g.pays)].map(x=>dayNo(x.date)),...live(g.reps).map(x=>dayNo(x.next)));
 const mask=w=>{let m=0;for(const i in w)m+=2**ix(+i);v(m)},when=x=>v(U-(x.u||0));
 b.push(1);v(U);v(D);str(g.id);when(g);str(g.name);b.push(ICON.indexOf(g.icon));v(ix(g.me)+1);v(g.people.length);for(const p of g.people){const q=p.upi&&upis.includes(p.id);v(p.id);when(p);str(p.name);b.push((p.out?1:0)|(q?2:0));if(q)str(p.upi)}
 const spend=(s,rep)=>{b.push(s.id>>>24,s.id>>>16&255,s.id>>>8&255,s.id&255);when(s);if(s.del){b.push(255);return}b.push(MODE.indexOf(s.mode)*32+CAT.indexOf(s.cat));str(s.title);v(s.amt);v(s.by?ix(s.by)+1:0);v(D-dayNo(rep?s.next:s.date));if(rep)b.push(s.day);mask(s.w);if(s.mode!=='even')g.people.forEach(p=>{if(s.w[p.id])v(s.w[p.id])})};
 v(g.spends.length);g.spends.forEach(s=>spend(s));v(g.reps.length);g.reps.forEach(s=>spend(s,true));v(g.pays.length);for(const x of g.pays){b.push(x.id>>>24,x.id>>>16&255,x.id>>>8&255,x.id&255);when(x);if(x.del){v(0);continue}v(ix(x.from)+1);v(ix(x.to)+1);v(x.amt);v(D-dayNo(x.date))}
 if(g.pool){b.push(1);when(g.pool);v(ix(g.pool.by));g.people.forEach(p=>v(g.pool.put[p.id]||0))}else b.push(0);b.push(...check(b));return's1'+to64(b)+'z'}
/* finds the link in any text. Gives {g, from} or throws 'none' (no link here), 'cut' (part is missing) or 'new' (made by a newer app) */
function unpack(txt){const m=/#(s\d)([A-Za-z0-9.-]*)/.exec(String(txt||''));if(!m)throw Error('none');if(m[1]!=='s1')throw Error('new');if(!m[2].endsWith('z'))throw Error('cut');let b;try{b=from64(m[2].slice(0,-1))}catch(e){throw Error('cut')}
 const c=check(b.slice(0,-2));if(b.length<12||c[0]!==b[b.length-2]||c[1]!==b[b.length-1])throw Error('cut');if(b[0]!==1)throw Error('new');
 let i=1;const end=b.length-2,by=()=>{if(i>=end)throw Error('cut');return b[i++]},v=()=>{let n=0,k=1,x;do{x=by();n+=(x&127)*k;k*=128}while(x>127&&k<2**50);return n},str=()=>{const n=v();if(i+n>end)throw Error('cut');i+=n;return new TextDecoder().decode(new Uint8Array(b.slice(i-n,i)))},id=()=>((by()<<24|by()<<16|by()<<8|by())>>>0);
 const U=v(),D=v(),g={id:str()};const when=()=>U-v();g.u=when();g.name=str();g.icon=ICON[by()];const me=v(),P=[];for(let n=v();n>0;n--){const p={id:v(),u:when(),name:str()},f=by();p.out=f&1;if(f&2)p.upi=str();P.push(p)}g.people=P;const pid=n=>P[n]?P[n].id:-1;
 const spend=rep=>{const s={id:id(),u:when()},f=by();if(f===255){s.del=1;return s}s.mode=MODE[f>>5];s.cat=CAT[f&31];s.title=str();s.amt=v();const y=v();s.by=y?pid(y-1):0;const d=noDay(Math.max(0,D-v()));if(rep){s.next=d;s.day=by()}else s.date=d;const m=v();s.w={};P.forEach((p,k)=>{if(Math.floor(m/2**k)%2)s.w[p.id]=s.mode==='even'?1:v()});return s};
 g.spends=Array.from({length:Math.min(v(),5000)},()=>spend());g.reps=Array.from({length:Math.min(v(),500)},()=>spend(true));g.pays=Array.from({length:Math.min(v(),5000)},()=>{const x={id:id(),u:when()},f=v();if(!f){x.del=1;return x}x.from=pid(f-1);x.to=pid(v()-1);x.amt=v();x.date=noDay(Math.max(0,D-v()));return x});
 if(by()){g.pool={u:when(),by:pid(v()),put:{}};P.forEach(p=>{const a=v();if(a)g.pool.put[p.id]=a})}const o=clean(g);if(!o)throw Error('cut');return{g:o,from:me?pid(me-1):0}}

const upiLink=(p,amt,note)=>`upi://pay?pa=${p.upi}&pn=${encodeURIComponent(p.name)}&am=${(amt/100).toFixed(2)}&cu=INR&tn=${encodeURIComponent(note)}`;
/* friendly titles for the story card. One for each person at most, nothing unkind */
function awards(g){const s=live(g.spends),by=f=>{const o={};s.filter(x=>x.by&&f(x)).forEach(x=>o[x.by]=(o[x.by]||0)+x.amt);return ids(o).sort((a,b)=>o[b]-o[a]||a-b)},cnt={};s.forEach(x=>{if(x.by)cnt[x.by]=(cnt[x.by]||0)+1});
 const first=live(g.pays).sort((a,b)=>a.date<b.date?-1:a.date>b.date?1:a.u-b.u).map(x=>x.from),name=g.icon==='beach'||g.icon==='motorbike'?'Trip Banker':'Group Banker',out=[],used=new Set;
 for(const[t,l]of[[name,by(()=>true)],['Lightning Payer',first],['Snacks Minister',by(x=>x.cat==='tea'||x.cat==='food')],['Road Captain',by(x=>x.cat==='fuel'||x.cat==='car')],['Room Boss',by(x=>x.cat==='rent'||x.cat==='stay')],['Shopping Star',by(x=>x.cat==='shop'||x.cat==='groc')],['Quick Wallet',ids(cnt).sort((a,b)=>cnt[b]-cnt[a]||a-b)]]){const p=l.find(i=>!used.has(i));if(p&&out.length<4){used.add(p);out.push([t,p])}}return out}
return{MAX,PEOPLE,CAT,ICON,stamp,rnd,hash,live,ids,share,adds,put,poolLeft,total,net,settle,nextOn,roll,clean,merge,pack,unpack,upiLink,awards,okUpi,okDay,dayNo}})();
if(typeof module!=='undefined')module.exports=SPLIT;
