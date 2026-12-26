// 90秒オープニングの全カット。renderAt(秒) で任意の時刻を決定的に描画する。
const Q=new URLSearchParams(location.search),CW=+(Q.get('w')||1920),cv=document.getElementById('cv');cv.width=CW;cv.height=CW*9/16;
const X=cv.getContext('2d',{willReadFrequently:true}),BEAT=.375,BARS=1.5;
const ez=x=>{x=clamp(x);return x*x*(3-2*x)},out=x=>1-Math.pow(1-clamp(x),3),back=x=>{x=clamp(x);return 1+2.7*Math.pow(x-1,3)+1.7*Math.pow(x-1,2)},inn=x=>Math.pow(clamp(x),3);
const pulse=(T,p=BEAT*2)=>Math.exp(-(T%p)*7);
const rnd=s=>{let a=s*1103515245+12345|0;return()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}};
const F={zen:(s,w=900)=>`${w} ${s}px ZenL,ZenJ`,kai:s=>`700 ${s}px KaiL,KaiJ`,dela:s=>`400 ${s}px DelaL,DelaJ`};
const _c={};function cache(k,w,h,fn){if(!_c[k]){const a=document.createElement('canvas');a.width=w;a.height=h;fn(a.getContext('2d'),w,h);_c[k]=a}return _c[k]}
function grad(c,stops,x0=0,y0=0,x1=0,y1=1080){const g=c.createLinearGradient(x0,y0,x1,y1);stops.forEach((s,i)=>Array.isArray(s)?g.addColorStop(s[0],s[1]):g.addColorStop(i/(stops.length-1),s));return g}
function bg(c,...st){c.fillStyle=grad(c,st);c.fillRect(-200,-200,2320,1480)}
function glow(c,x,y,r,col,a=1){const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,col);g.addColorStop(1,col.replace(/[\d.]+\)$/,'0)'));c.save();c.globalAlpha*=a;c.globalCompositeOperation='screen';c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r);c.restore()}
function txt(c,s,x,y,font,fill,o={}){c.save();c.translate(x,y);if(o.rot)c.rotate(o.rot);if(o.s)c.scale(o.s,o.s);c.globalAlpha*=o.a??1;c.font=font;c.textAlign=o.al||'center';c.textBaseline=o.bl||'middle';if(o.ls)c.letterSpacing=o.ls+'px';c.lineJoin='round';
  if(o.sh){c.shadowColor=o.sh;c.shadowBlur=(o.shb||18)*CW/1920}
  for(const[col,w]of o.st||[]){c.strokeStyle=col;c.lineWidth=w;c.strokeText(s,0,0)}c.fillStyle=fill;c.fillText(s,0,0);c.restore()}
function chars(c,s,x,y,font,fill,lt,o={}){ // 1文字ずつ出る
  c.save();c.font=font;const ls=o.ls||0,ws=[...s].map(q=>c.measureText(q).width+ls),W=ws.reduce((a,b)=>a+b,0);let p=o.al=='left'?x:x-W/2;[...s].forEach((q,i)=>{const k=clamp((lt-i*(o.d||.05))/.3);if(k>0)txt(c,q,p+ws[i]/2,y+(1-out(k))*(o.dy??30),font,fill,{...o,al:'center',ls:0,a:k*(o.a??1),s:o.pop?back(k):1});p+=ws[i]});c.restore()}
// ---------- 花びら ----------
function petals(c,T,n,o={}){const R=rnd(o.seed||3);c.save();for(let i=0;i<n;i++){const z=.35+R()*R()*(o.big||1.5),x0=R()*2300,y0=R()*1300,sp=(60+R()*70)*z,ph=R()*9,vx=(o.vx??-130)*z,vy=(o.vy??1)*sp;
  let x=((x0+vx*T+Math.sin(T*1.3+ph)*40)%2300+2300)%2300-190,y=((y0+vy*T)%1300+1300)%1300-110;const s=13*z;c.save();c.translate(x,y);c.rotate(T*(1+R())+ph);c.scale(1,.45+.55*Math.abs(Math.sin(T*1.7+ph)));c.globalAlpha=(o.a??.95)*(z>1.3?.8:1);
  c.fillStyle=(o.col||['#ffd3e0','#ffc0d3','#ffe6ee'])[i%3];c.beginPath();c.moveTo(0,s);c.bezierCurveTo(-s*1.2,s*.2,-s*.8,-s,-s*.15,-s);c.lineTo(0,-s*.7);c.lineTo(s*.15,-s);c.bezierCurveTo(s*.8,-s,s*1.2,s*.2,0,s);c.fill();c.restore()}c.restore()}
function sparkle(c,x,y,r,col='#fff',a=1){c.save();c.translate(x,y);c.globalAlpha*=a;c.fillStyle=col;c.beginPath();for(let i=0;i<8;i++){const q=i*Math.PI/4,k=i%2?r*.16:r;c.lineTo(Math.cos(q)*k,Math.sin(q)*k)}c.fill();c.restore()}
function sparkles(c,T,n,seed=5,col='#fff'){const R=rnd(seed);for(let i=0;i<n;i++){const x=R()*1920,y=R()*1080,ph=R()*3,k=Math.max(0,Math.sin((T+ph)*3.2));sparkle(c,x,y,(8+R()*24)*k,col,k*.9)}}
// ---------- 背景素材 ----------
function cumulus(c,x,y,w,seed,lit='#fff',sh='#c3dcf2'){const R=rnd(seed),B=[];for(let i=0;i<46;i++){const u=R()*2-1,h=(1-u*u)*(.45+.3*Math.sin(u*5+seed));B.push([x+u*w*.5,y-R()*h*w*.42,w*(.05+.075*R()*(1.2-u*u*.6))])}
  c.fillStyle=sh;for(const[a,b,r]of B){c.beginPath();c.arc(a,b,r,0,TAU);c.fill()}c.fillStyle=lit;for(const[a,b,r]of B){c.beginPath();c.arc(a-r*.14,b-r*.2,r*.88,0,TAU);c.fill()}
  c.fillStyle=sh;c.globalAlpha=.55;for(let i=0;i<14;i++){const u=R()*2-1;c.beginPath();c.ellipse(x+u*w*.42,y+w*.01-R()*w*.05,w*(.05+R()*.05),w*.026,0,0,TAU);c.fill()}c.globalAlpha=1}
const skyDay=()=>cache('skyDay',2400,1350,c=>{c.fillStyle=grad(c,['#3f8fe0','#79c1f4','#c9ecfb','#fdf3ea'],0,0,0,1350);c.fillRect(0,0,2400,1350);c.globalAlpha=1;
  cumulus(c,350,1010,900,4);cumulus(c,1950,960,1000,9);cumulus(c,1180,1150,1300,12);cumulus(c,1330,380,380,21);cumulus(c,520,300,300,33)});
const skySet=()=>cache('skySet',2400,1350,c=>{c.fillStyle=grad(c,['#3b2f78','#8a4a92','#e8697b','#ffab6b','#ffe0a0'],0,0,0,1350);c.fillRect(0,0,2400,1350);
  cumulus(c,500,760,1000,6,'#ffb18c','#b95a86');cumulus(c,1900,700,900,15,'#ffa17f','#a04f87');cumulus(c,1250,330,520,8,'#e9839a','#8a4a92');cumulus(c,1200,980,1300,19,'#ffd09a','#ef7f78')});
const stars=()=>cache('stars',2400,1350,c=>{c.fillStyle=grad(c,['#0c1238','#1f2a68','#5a4a8f','#d98a9b','#ffd9a8'],0,0,0,1350);c.fillRect(0,0,2400,1350);const R=rnd(2);for(let i=0;i<420;i++){const y=R()*R()*950;c.globalAlpha=(.3+R()*.7)*(1-y/950);c.fillStyle='#fff';c.beginPath();c.arc(R()*2400,y,.6+R()*2,0,TAU);c.fill()}});
const city=(k,col,win,seed,h)=>cache('city'+k,2600,700,c=>{const R=rnd(seed);let x=0;while(x<2600){const w=55+R()*110,H=h*(.35+R()*.65);c.fillStyle=col;c.fillRect(x,700-H,w,H);if(R()>.7)c.fillRect(x+w/2-2,700-H-40,4,40);if(win){c.fillStyle=win;for(let a=x+10;a<x+w-12;a+=17)for(let b=700-H+14;b<690;b+=22)if(R()>.62){c.globalAlpha=.35+R()*.6;c.fillRect(a,b,8,11)}c.globalAlpha=1}x+=w+R()*10}});
const tree=(k,seed,cols=['#d9769b','#f09cb9','#ffbfd3','#ffe0ea'],trunk='#5d3b3c')=>cache('tree'+k,1800,1500,c=>{const R=rnd(seed);
  const br=(x,y,a,l,w)=>{const x2=x+Math.cos(a)*l,y2=y+Math.sin(a)*l;c.strokeStyle=trunk;c.lineWidth=w;c.lineCap='round';c.beginPath();c.moveTo(x,y);c.quadraticCurveTo((x+x2)/2+R()*30-15,(y+y2)/2,x2,y2);c.stroke();if(w<22)pts.push([(x+x2)/2,(y+y2)/2]);if(w>7){br(x2,y2,a-.25-R()*.45,l*.76,w*.64);br(x2,y2,a+.25+R()*.45,l*.76,w*.64)}else pts.push([x2,y2])},pts=[];
  br(900,1500,-Math.PI/2+.06,330,64);
  for(let L=0;L<4;L++){c.fillStyle=cols[L];for(const[x,y]of pts)for(let i=0;i<9;i++){const a=R()*TAU,r=R()*110;c.globalAlpha=.92;const q=(30-L*5)*(.5+R()*.8);c.beginPath();c.arc(x+Math.cos(a)*r-L*9,y+Math.sin(a)*r*.75-L*13,q,0,TAU);c.fill()}}c.globalAlpha=1});
const putTree=(c,k,x,y,h,flip)=>{const m=tree(k,k=='a'?5:14),q=h/1500;c.save();c.translate(x,y);c.scale(flip?-q:q,q);c.drawImage(m,-900,-1500);c.restore()};
const rack=()=>cache('rack',300,860,c=>{c.fillStyle='#2b3350';c.beginPath();c.roundRect(0,0,300,860,10);c.fill();c.fillStyle='#1a2038';c.fillRect(18,18,264,824);for(let i=0;i<15;i++){const y=28+i*54;c.fillStyle=i%4==3?'#3c4668':'#4b5680';c.beginPath();c.roundRect(24,y,252,44,4);c.fill();c.fillStyle='#141a30';for(let k=0;k<12;k++)c.fillRect(36+k*14,y+10,10,9),c.fillRect(36+k*14,y+24,10,9)}
  const R=rnd(8);c.lineWidth=4;for(let i=0;i<16;i++){c.strokeStyle=['#4ec3e0','#f2b84b','#e8627c','#6fd39a'][i%4];const x=40+R()*150,y=45+(R()*12|0)*54,y2=y+54*(1+(R()*3|0));c.beginPath();c.moveTo(x,y);c.bezierCurveTo(x+60+R()*50,y+10,x+60+R()*50,y2-10,x+20,y2);c.stroke()}});
const labBg=(k)=>cache('lab'+k,2300,1300,c=>{const dawn=k=='dawn',set=k=='set';
  c.fillStyle=grad(c,dawn?['#2c3565','#5a5689','#8a6f92']:set?['#d99a86','#f3c3a0','#e9ab90']:['#dcebf3','#f5f8f8','#efe6df'],0,0,0,1300);c.fillRect(0,0,2300,1300);
  // 窓
  c.save();c.beginPath();c.roundRect(760,110,860,640,12);c.clip();c.drawImage(dawn?stars():set?skySet():skyDay(),700,60,1000,760);c.globalAlpha=.75;c.drawImage(city('win',dawn?'#2a2c5c':set?'#7a4270':'#8fb4d6',dawn?'#ffd98c':0,5,420),650,420,1100,340);c.globalAlpha=1;c.restore();
  c.strokeStyle=dawn?'#8d8ab5':'#fff';c.lineWidth=20;c.strokeRect(760,110,860,640);c.lineWidth=12;c.beginPath();c.moveTo(1190,110);c.lineTo(1190,750);c.moveTo(760,340);c.lineTo(1620,340);c.stroke();
  const wood=dawn?'#4b3d5c':'#b98a68',wd=dawn?'#352c48':'#94694d';
  // 棚
  for(const y of[250,470,690]){c.fillStyle=wood;c.fillRect(90,y,560,18);c.fillStyle=wd;c.fillRect(90,y+18,560,7)}
  const R=rnd(k.length+40);for(const y of[250,470]){let x=105;while(x<610){const v=R();if(v<.6){const w=18+R()*20,h=100+R()*60;c.fillStyle=['#c0566b','#4f7fae','#5c9c86','#d9a354','#7a6aa8','#e8ddd0'][R()*6|0];c.fillRect(x,y-h,w,h);c.fillStyle='rgba(255,255,255,.45)';c.fillRect(x+4,y-h+14,w-8,6);x+=w+3}else{const col=['#7fd9ef','#ff9dbb','#b9e88c','#ffd27a'][R()*4|0];c.fillStyle='rgba(230,245,255,.6)';c.beginPath();c.moveTo(x+22,y-86);c.lineTo(x+22,y-52);c.lineTo(x+2,y);c.lineTo(x+62,y);c.lineTo(x+42,y-52);c.lineTo(x+42,y-86);c.fill();c.fillStyle=col;c.beginPath();c.moveTo(x+14,y-30);c.lineTo(x+2,y);c.lineTo(x+62,y);c.lineTo(x+50,y-30);c.fill();x+=74}}}
  c.fillStyle='#fff';c.globalAlpha=dawn?.35:1;c.fillRect(130,560,190,118);c.globalAlpha=1;c.strokeStyle=wd;c.strokeRect(130,560,190,118);txt(c,'観測日誌',225,620,F.zen(34),dawn?'#ddd':'#7a4a44');
  c.drawImage(rack(),1710,110);if(dawn){c.fillStyle='rgba(20,20,60,.35)';c.fillRect(1710,110,300,860)}
  // 机
  c.fillStyle=wood;c.fillRect(0,960,2300,60);c.fillStyle=wd;c.fillRect(0,1020,2300,300)});
function leds(c,T,x,y){const R=rnd(77);for(let i=0;i<15;i++)for(let k=0;k<4;k++){const on=Math.sin(T*(4+R()*14)+R()*9)>0;c.fillStyle=on?['#7dffb2','#6fe3ff','#ffd76a'][(i+k)%3]:'#24304c';c.fillRect(x+216+k*13,y+44+i*54,7,7)}}
function network(c,T,o={}){const N=o.nodes,L=o.links,k=o.k??1;c.save();c.lineCap='round';L.forEach(([a,b],i)=>{const q=clamp(k*L.length*1.0-i*.7);if(!q)return;const A=N[a],B=N[b],x=lerp(A[0],B[0],q),y=lerp(A[1],B[1],q);c.strokeStyle=o.line||'rgba(255,255,255,.35)';c.lineWidth=9;c.beginPath();c.moveTo(A[0],A[1]);c.lineTo(x,y);c.stroke();c.strokeStyle=o.line2||'#7fe6ff';c.lineWidth=3;c.beginPath();c.moveTo(A[0],A[1]);c.lineTo(x,y);c.stroke();
  if(q>=1)for(let j=0;j<2;j++){const u=(T*.9+i*.37+j*.5)%1;c.fillStyle='#fff';c.beginPath();c.arc(lerp(A[0],B[0],u),lerp(A[1],B[1],u),6,0,TAU);c.fill();glow(c,lerp(A[0],B[0],u),lerp(A[1],B[1],u),34,'rgba(160,240,255,.8)')}});
  N.forEach(([x,y,l],i)=>{const q=back(k*N.length*1.1-i*.8);if(q<=0)return;c.save();c.translate(x,y);c.scale(q,q);glow(c,0,0,95,'rgba(110,210,255,.45)',.7+.3*Math.sin(T*5+i));c.fillStyle=o.fill||'#17335f';c.strokeStyle='#8eeaff';c.lineWidth=4;c.beginPath();c.arc(0,0,40,0,TAU);c.fill();c.stroke();
    c.strokeStyle='#fff';c.lineWidth=5;for(let a=0;a<4;a++){c.save();c.rotate(a*Math.PI/2+Math.PI/4);c.beginPath();c.moveTo(9,0);c.lineTo(25,0);c.moveTo(18,-6);c.lineTo(25,0);c.lineTo(18,6);c.stroke();c.restore()}if(l)txt(c,l,0,62,F.zen(24),'#dff8ff');c.restore()});c.restore()}
function rays(c,x,y,n,a,col,rot=0){c.save();c.translate(x,y);c.rotate(rot);c.fillStyle=col;c.globalAlpha*=a;for(let i=0;i<n;i++){c.rotate(TAU/n);c.beginPath();c.moveTo(0,0);c.lineTo(2400,-2400*Math.PI/n*.5);c.lineTo(2400,2400*Math.PI/n*.5);c.fill()}c.restore()}
function stripes(c,T,a,b,w=90,sp=60,ang=-.4){c.fillStyle=a;c.fillRect(-100,-100,2200,1300);c.save();c.translate(960,540);c.rotate(ang);c.fillStyle=b;for(let x=-1500+((T*sp)%(w*2));x<1500;x+=w*2)c.fillRect(x,-1500,w,3000);c.restore()}
function dots(c,T,col,a=.5,g=54){c.save();c.fillStyle=col;c.globalAlpha=a;for(let j=0;j<22;j++)for(let i=0;i<38;i++){const x=i*g+(j%2)*g/2-((T*30)%g),y=j*g,r=g*.34*clamp(y/1080);c.beginPath();c.arc(x,y,r,0,TAU);c.fill()}c.restore()}
function speed(c,T,n,x,y,col='rgba(255,255,255,.8)'){const R=rnd((T*15|0)+1);c.fillStyle=col;for(let i=0;i<n;i++){const a=R()*TAU,r=620+R()*330,w=.004+R()*.012;c.beginPath();c.moveTo(x+Math.cos(a)*r,y+Math.sin(a)*r*.75);c.lineTo(x+Math.cos(a-w)*2000,y+Math.sin(a-w)*2000);c.lineTo(x+Math.cos(a+w)*2000,y+Math.sin(a+w)*2000);c.fill()}}
const blink=T=>{const k=T%2.9;return k<.14?Math.abs(k/.07-1):1};
function cam(c,x,y,z,r=0){c.translate(960,540);c.rotate(r);c.scale(z,z);c.translate(-x,-y)}
function logo(c,lt,T,x,y,s,menu){
  c.save();c.translate(x,y);c.scale(s,s);
  const q=back(lt/.55);c.save();c.scale(q,q);
  // 花の台座
  c.save();c.rotate(T*.12);for(let i=0;i<5;i++){c.rotate(TAU/5);c.fillStyle='rgba(255,190,210,.92)';c.strokeStyle='#fff';c.lineWidth=8;c.beginPath();c.moveTo(0,0);c.bezierCurveTo(-190,-110,-150,-330,-38,-330);c.lineTo(0,-285);c.lineTo(38,-330);c.bezierCurveTo(150,-330,190,-110,0,0);c.fill();c.stroke()}c.restore();
  c.restore();
  const g=grad(c,['#ff6d8d','#c43d55','#8f2140'],0,-100,0,90),g2=grad(c,['#ffd873','#ee9b2f','#c9641e'],0,-190,0,-90);
  chars(c,'ENCOR',0,-142,F.dela(112),g2,lt-.12,{ls:14,d:.05,pop:1,st:[['#7a2436',34],['#fff',20]]});
  chars(c,'合格ストーリー',0,8,F.kai(172),g,lt-.3,{ls:-4,d:.055,pop:1,st:[['#7a2436',42],['#fff',27]]});
  const r=out((lt-.85)/.5);if(r>0){c.save();c.globalAlpha*=r;c.scale(r,1);c.fillStyle='#7a2436';c.beginPath();c.moveTo(-440,112);c.lineTo(440,112);c.lineTo(410,148);c.lineTo(440,184);c.lineTo(-440,184);c.lineTo(-410,148);c.closePath();c.fill();txt(c,'〜 タキとキミの合格実験 〜',0,149,F.zen(43),'#fff');c.restore()}
  const h=back((lt-.7)/.4);if(h>0){c.save();c.translate(505,-120);c.rotate(.28+Math.sin(T*2)*.05);c.scale(h,h);LW=1;tube(c,0,0,0,1.75,['#ffb7cb','#ef4d70'],T);c.restore()}
  const sw=((lt-1.4)%4.5)/1.0;if(sw>0&&sw<1)for(let i=0;i<6;i++)sparkle(c,-600+sw*1250+i*13,-150+Math.sin(i*2.3+sw*5)*120,(34-i*3)*Math.sin(sw*Math.PI),'#fffbe0');
  c.restore()}
// ---------- カット ----------
const SUN=['#ffd2b0','#e59aa8','#a86fae'];
const CUT=[
[0,3,(c,t,T)=>{c.save();cam(c,1010+t*10,540-t*16,1.06);c.drawImage(stars(),-200,-160);const s=ez(t/3);glow(c,1330,900-s*40,700,'rgba(255,190,130,.9)',.55+.4*s);c.globalAlpha=.8;c.drawImage(city('f','#5b4c86',0,3,430),-150-t*5,470);c.globalAlpha=1;c.drawImage(city('n','#1c1c48','#ffd98c',11,330),-250-t*14,540);c.fillStyle='#1c1c48';c.fillRect(-300,1230,2700,300);c.restore();
  chars(c,'──  観測開始。',960,480,F.kai(66),'#fff',t-.7,{ls:14,d:.09,sh:'rgba(255,190,200,.9)'});txt(c,'05:30',960,570,F.zen(30,500),'#ffe7d6',{a:ez((t-1.6)/.5),ls:10})}],
[3,6,(c,t,T)=>{c.save();cam(c,1080+t*8,560,1.06+t*.02);c.drawImage(labBg('dawn'),-100,-60);leds(c,T,1610,50);glow(c,1090,520,700,'rgba(255,170,140,.6)',.5+.15*t);
  taki(c,1090,410,.98,T,{back:1,wind:{x:.05},tint:['#8d86c8','#5a5495'],rim:'#ffc39a',rimX:1.1});
  c.fillStyle='#3b3150';c.fillRect(-100,900,2300,60);c.fillStyle='#2b2440';c.fillRect(-100,960,2300,400);
  c.save();c.translate(560,900);c.fillStyle='#c43d55';c.beginPath();c.roundRect(-44,-92,88,92,[4,4,18,18]);c.fill();c.strokeStyle='#c43d55';c.lineWidth=13;c.beginPath();c.arc(48,-48,22,-1.4,1.4);c.stroke();for(let i=0;i<4;i++){const u=(T*.35+i*.25)%1;glow(c,Math.sin(u*6+i)*16,-110-u*150,42,'rgba(255,255,255,.35)',Math.sin(u*Math.PI))}c.restore();c.restore();
  c.save();c.globalAlpha=ez(t/.6);txt(c,'仮説',330,330,F.kai(50),'#ffd9e2',{ls:12});c.restore();chars(c,'キミは、合格する。',420,430,F.kai(72),'#fff',t-.6,{ls:4,d:.08,sh:'rgba(255,140,170,.9)'})}],
[6,12,(c,t,T)=>{c.save();cam(c,1100,600-t*12,1.05+.012*pulse(T));c.drawImage(skyDay(),-150,-150);c.restore();rays(c,960,500,18,.13,'#fff',T*.08);putTree(c,'a',70-t*6,1120,1230);putTree(c,'b',1850+t*6,1120,1230,1);
  petals(c,T,90,{vx:-190});logo(c,t,T,960,520,1+.018*pulse(T))}],
[12,18,(c,t,T)=>{const p=t*16;c.drawImage(skyDay(),-120-t*3,-220);c.globalAlpha=.55;c.drawImage(city('d','#8db8dd',0,7,380),-200-t*6,150);c.globalAlpha=1;
  for(let i=0;i<5;i++)putTree(c,'ab'[i%2],60+i*470-p,860,900,i==3);
  c.fillStyle=grad(c,['#c6d9a8','#9cc08a'],0,800,0,900);c.fillRect(0,800,1920,300);
  c.strokeStyle='#fdf8f4';c.lineWidth=10;c.beginPath();c.moveTo(0,770);c.lineTo(1920,770);c.moveTo(0,820);c.lineTo(1920,820);for(let x=-(p*1.2)%180;x<2000;x+=180){c.moveTo(x,745);c.lineTo(x,870)}c.stroke();
  c.fillStyle=grad(c,['#f3dcd8','#dfbcc0'],0,850,0,1080);c.fillRect(0,865,1920,300);const R=rnd(31);for(let i=0;i<130;i++){c.fillStyle=['#ffc4d6','#ffe3ec'][i%2];c.globalAlpha=.85;c.beginPath();c.ellipse(R()*2000-p*1.6,880+R()*200,9,4,R(),0,TAU);c.fill()}c.globalAlpha=1;
  const wk=T*Math.PI/BEAT,sc=.52+.022*t,ft=985+t*9;c.fillStyle='rgba(140,80,100,.28)';c.beginPath();c.ellipse(1300,ft,190*sc,26*sc,0,0,TAU);c.fill();
  taki(c,1300,ft-1290*sc-Math.abs(Math.sin(wk))*7,sc,T,{full:1,walk:wk,exp:t<3?'calm':'smile',blink:blink(T),yaw:-.35,tilt:Math.sin(wk)*.02,wind:{x:.3,a:1.3},rim:'#fff3d8',rimW:4});
  petals(c,T,90,{vx:-230,big:2.8});
  chars(c,'いつもの朝。',190,430,F.kai(76),'#fff',t-.5,{al:'left',st:[['#b02f4a',20]],d:.07});chars(c,'いつもの道。',190,540,F.kai(76),'#fff',t-2,{al:'left',st:[['#b02f4a',20]],d:.07});chars(c,'──の、はずだった。',190,660,F.kai(56),'#fff',t-3.6,{al:'left',st:[['#b02f4a',18]],d:.07})}],
[18,24,(c,t,T)=>{const z=t<3?1.12:1.0,q=t%3;c.save();cam(c,1150-q*14,560,z+q*.012);c.drawImage(labBg('day'),-100,-60);leds(c,T,1610,50);c.restore();c.fillStyle='rgba(255,250,245,.25)';c.fillRect(0,0,1920,1080);
  if(t<3){const e=out(t/.5);taki(c,1220+(1-e)*500,440,1.75,T,{pose:'tube',exp:'smug',blink:blink(T+1),yaw:-.35-.15*Math.sin(t),tilt:.05,rim:'#fff',rimW:6});
    chars(c,'「やあ。」',500,400,F.zen(92),'#c43d55',t-.5,{pop:1,st:[['#fff',22]]});chars(c,'キミが例の被験者だね？',500,530,F.zen(50),'#6a3a36',t-1.1,{st:[['#fff',16]],d:.04})}
  else{const e=out(q/.4);taki(c,700-(1-e)*500,440,1.75,T,{pose:'point',exp:q>1.5?'happy':'kira',mouth:'open',talk:.6+.4*Math.abs(Math.sin(T*9)),yaw:.35,tilt:-.07,rim:'#fff',rimW:6});
    chars(c,'今日から毎日、',1390,410,F.zen(66),'#6a3a36',q-.3,{pop:1,st:[['#fff',18]]});chars(c,'データ提出！',1390,540,F.zen(110),'#c43d55',q-.8,{pop:1,st:[['#fff',24]]})}
  petals(c,T,14,{vx:-60,seed:9})}],
[24,27,(c,t,T)=>{bg(c,'#0e1c46','#1c3a78','#3a2a6a');c.save();c.strokeStyle='rgba(130,200,255,.14)';c.lineWidth=2;c.beginPath();for(let x=-((T*30)%80);x<1920;x+=80){c.moveTo(x,0);c.lineTo(x,1080)}for(let y=0;y<1080;y+=80){c.moveTo(0,y);c.lineTo(1920,y)}c.stroke();c.restore();
  c.save();cam(c,960+t*20,540,1+t*.03,-.03);network(c,T,{k:t/1.6,nodes:[[320,300,'CORE-1'],[320,780,'CORE-2'],[700,540,'OSPF'],[1080,250,'VXLAN'],[1080,830,'BGP'],[1450,540,'EIGRP'],[1700,250,'QoS'],[1700,830,'SD-WAN']],links:[[0,1],[0,2],[1,2],[2,3],[2,4],[3,4],[3,5],[4,5],[5,6],[5,7],[3,6],[4,7]]});c.restore();
  const w=['覚えて、','解いて、','間違えて、','もう一回。'],i=Math.min(3,t/.75|0);txt(c,w[i],960,540,F.dela(170),'#fff',{s:1+.35*(1-out((t-i*.75)/.18)),st:[['#c43d55',36]],rot:-.05})}],
[27,30,(c,t,T)=>{stripes(c,T,'#ffe3e6','#ffd3da',70,50);c.save();cam(c,960-t*18,540,1+t*.015);taki(c,960,370,4.6,T,{exp:'serious',blink:t>1.15&&t<1.4?Math.abs((t-1.275)/.125):1,yaw:-.1,gx:t<1.3?-.9:0,wind:{x:.12}});c.restore();
  c.fillStyle='#2b1220';c.fillRect(0,0,1920,170);c.fillRect(0,910,1920,170);chars(c,'その瞳は、データしか見ていない',960,85,F.kai(54),'#ffdbe2',t-.2,{ls:8,d:.04});chars(c,'──なんて、嘘。',960,995,F.kai(60),'#ff9db2',t-1.5,{ls:8,d:.06})}],
[30,36,(c,t,T)=>{stripes(c,T,'#c43d55','#cf4b63',120,70,-.35);const e=out(t/.45);c.fillStyle='#fff6f0';c.beginPath();c.moveTo(1920,0);c.lineTo(1920-e*860,0);c.lineTo(1920-e*1190,1080);c.lineTo(1920,1080);c.fill();c.fillStyle='#e0a13c';c.beginPath();c.moveTo(1920-e*860,0);c.lineTo(1920-e*860-26,0);c.lineTo(1920-e*1190-26,1080);c.lineTo(1920-e*1190,1080);c.fill();
  c.save();c.globalAlpha=.16;txt(c,'TAKI',1330-t*24,860,F.dela(400),'#c43d55');c.restore();
  const s=t<3?0:1,k=out((t-s*3)/.45);taki(c,1440+(1-k)*(s?-160:260),s?420:225,s?1.45:.66,T,{full:!s,pose:s?'mug':'tube',exp:s?(t>4.4?'dere':'calm'):'smug',blink:blink(T),yaw:s?-.2:-.3,tilt:s?.06:.02,wind:{x:.18}});
  const n=back((t-.35)/.45);txt(c,'早瀬 タキ',490,430,F.kai(178),'#fff',{s:Math.max(0,n),st:[['#7a1b2e',30]]});txt(c,'H A Y A S E   T A K I',470,570,F.zen(38),'#ffd9a0',{a:ez((t-.8)/.3)});
  c.save();c.globalAlpha=ez((t-1)/.3);c.fillStyle='#fff';c.fillRect(110,620,660*out((t-1)/.5),4);c.restore();
  chars(c,'検証ラボの同期。自称・天才エンジニア。',110,690,F.zen(36),'#fff',t-1.3,{d:.025,al:'left'});chars(c,'好物：コーヒーと、キミのデータ。',110,755,F.zen(36),'#fff',t-3.2,{d:.03,al:'left'});petals(c,T,16,{seed:4})}],
[36,42,(c,t,T)=>{c.save();cam(c,1010+t*14,560-t*8,1.1-t*.01);c.drawImage(skySet(),-250,-200);glow(c,960,760,640,'rgba(255,220,150,.95)');c.globalAlpha=.85;c.drawImage(city('s1','#a24f7c',0,3,380),-200,420);c.globalAlpha=1;c.drawImage(city('s2','#5b2f63','#ffcf7a',11,260),-260,500);
  c.fillStyle='#3b2149';c.fillRect(-300,1000,2700,400);c.strokeStyle='#3b2149';c.lineWidth=9;c.beginPath();for(let y of[800,880,960]){c.moveTo(-300,y);c.lineTo(2400,y)}for(let x=-300;x<2400;x+=210){c.moveTo(x,790);c.lineTo(x,1010)}c.stroke();
  taki(c,1290,460,.86,T,{back:1,full:1,wind:{x:-.75,a:1.6},tint:['#d98f9a','#7a4a86'],rim:'#ffe0a0',rimX:1,rimW:8});c.restore();petals(c,T,26,{vx:-260,col:['#ffb59a','#ffcfa8','#ff9d9d']});
  chars(c,'結果が出ない日も、',420,400,F.kai(68),'#fff',t-.6,{sh:'rgba(80,20,60,.9)',d:.09,ls:4});chars(c,'眠れない夜も。',420,510,F.kai(68),'#fff',t-3,{sh:'rgba(80,20,60,.9)',d:.09,ls:4})}],
[42,45,(c,t,T)=>{c.save();cam(c,1150+t*8,560,1.18);c.drawImage(labBg('set'),-100,-60);c.restore();c.fillStyle='rgba(255,150,110,.25)';c.fillRect(0,0,1920,1080);const a=t<1.5;taki(c,1180,430,2.05,T,{exp:a?'tsun':'sad',pose:'shy',yaw:a?-.85:-.15,tilt:a?-.05:.07,gx:a?-.8:.2,gy:a?0:.4,blink:blink(T+1.55),tint:['#fff0e0','#ffc0b0'],rim:'#fff0c0',rimW:9,wind:{x:.1}});
  chars(c,'「べ、別に…」',430,400,F.zen(68),'#fff',t-.15,{st:[['#a83f5c',18]],d:.05});chars(c,'心配なんて、してない。',470,520,F.zen(50),'#fff',t-1.5,{st:[['#a83f5c',16]],d:.05});petals(c,T,14,{vx:-80})}],
[45,48,(c,t,T)=>{const end=t>2.63;bg(c,'#2c1f55','#7a3d78','#e87f86');const k=ez(t/2.6);rays(c,960,540,24,.10+k*.2,'#ffe7c0',T*.3);const d=Math.min(30,1+Math.floor(inn(t/2.6)*30+t*3));
  for(let i=0;i<30;i++){const x=270+(i%10)*153,y=300+(i/10|0)*170,on=i<d;c.save();c.translate(x,y);c.fillStyle=on?'#fff6ee':'rgba(255,255,255,.12)';c.beginPath();c.roundRect(-62,-66,124,132,14);c.fill();txt(c,String(i+1),0,-36,F.zen(26),on?'#a77':'rgba(255,255,255,.4)');if(on){c.save();c.translate(0,18);c.rotate(-.2);txt(c,'済',0,0,F.kai(66),'#c43d55');c.restore()}c.restore()}
  c.fillStyle=`rgba(60,20,60,${.35*k})`;c.fillRect(0,0,1920,1080);txt(c,`${d}日連続`,960,870,F.dela(130+k*50),'#fff',{st:[['#c43d55',34]]});
  if(t>2){c.fillStyle=`rgba(255,250,245,${inn((t-2)/.62)})`;c.fillRect(0,0,1920,1080)}if(end)txt(c,'──実験、開始。',960,540,F.kai(92),'#c43d55',{ls:10})}],
[48,54,(c,t,T)=>{const p=t<3?0:1,q=t-p*3;c.save();cam(c,1130+Math.sin(T)*30,640-t*28,1.12+.02*pulse(T),Math.sin(T*.7)*.05);c.drawImage(skyDay(),-300,-250,2700,1600);c.restore();rays(c,960,1100,20,.14,'#fff',T*.1);
  if(!p){const e=out(t/.7);speed(c,T,34,960,520);taki(c,1000,1250-e*980+Math.sin(T*2)*14,.66+.02*t,T,{full:1,float:1,pose:'fly',exp:'happy',rot:-.16+Math.sin(T*1.1)*.07,wind:{x:.65*Math.sin(T*.9+1),a:2.4},rim:'#fff6d8'})}
  else{const e=out(q/.4);taki(c,1220+(1-e)*600,430+Math.sin(T*2)*12,1.75,T,{pose:'reach',exp:'kira',yaw:-.3,tilt:-.1+Math.sin(T*2)*.02,wind:{x:.8,a:2.2},rim:'#fff6d8',talk:.75+.25*Math.sin(T*8)});
    chars(c,'キミとなら、',470,400,F.zen(92),'#fff',q-.2,{st:[['#e0567a',24]],pop:1});chars(c,'有意差アリ！',500,560,F.dela(118),'#ffe27a',q-.8,{st:[['#fff',44],['#c43d55',30]],pop:1})}
  petals(c,T,150,{vx:-420,big:2.4});sparkles(c,T,16)}],
[54,60,(c,t,T)=>{const i=Math.min(7,t/.75|0),q=t-i*.75,L=[['smug','tube','#c43d55','#d8566c','ニヤリ',.4],['tsun','shy','#3b6fb8','#4d83cb','ツン',-.7],['kira','reach','#e79a1e','#f2af3d','キラキラ',.1],['dere','shy','#e76a94','#f285a9','デレ',-.2],['happy','fly','#2fa58a','#45bba0','大発見！',0],['calm','mug','#8a5a3e','#9d6c4e','一服。',.2],['serious','point','#5a4aa8','#6d5dbb','検証中',-.4],['tear','stand','#e0567a','#ee7391','……よかった',0]][i];
  stripes(c,T,L[2],L[3],80,220*(i%2?1:-1),i%2?.5:-.5);dots(c,T,'#fff',.22);const e=back(q/.22),l=i%2;taki(c,l?690:1230,(q<.2?1-e:0)*300+430,1.85*(1+.03*pulse(T)),T,{exp:L[0],pose:L[1],yaw:L[5],tilt:l?-.08:.08,glow:'#ffffff',glowW:22,wind:{x:l?.25:-.25,a:1.6}});
  txt(c,L[4],l?1400:500,560,F.dela(L[4].length>4?118:170),'#fff',{s:Math.max(.01,e),rot:l?.09:-.09,st:[['rgba(40,10,30,.85)',34]]});txt(c,`SAMPLE #0${i+1}`,l?1400:500,740,F.zen(38),'#fff',{rot:l?.09:-.09,ls:8})}],
[60,66,(c,t,T)=>{bg(c,'#0a1036','#25246b','#7a3f8f');c.drawImage(stars(),-200,-180-t*10,2400,1350);c.save();c.globalAlpha=.5;c.drawImage(city('n2','#141440','#8fe3ff',17,420),-250-t*40,380);c.restore();
  const N=[],K=[];for(let i=0;i<12;i++){N.push([i*330-t*520+260,790+Math.sin(i*1.7)*130]);if(i)K.push([i-1,i]);if(i>1&&i%2)K.push([i-2,i])}network(c,T,{nodes:N,links:K,k:3});
  const y=265+Math.sin(T*2.2)*22;for(let i=5;i>0;i--)glow(c,1290-i*95,y+190+i*18,150,'rgba(255,150,190,.5)',.6-i*.09);
  taki(c,1290,y,.72,T,{full:1,float:1,pose:'reach',exp:t<3?'kira':'smile',blink:blink(T),rot:.24,yaw:.5,wind:{x:-.95,a:2.4},tint:['#fff2f6','#cfc2ff'],rim:'#9ff0ff',glow:'rgba(150,220,255,.8)',glowW:36});
  petals(c,T,60,{vx:-620,col:['#ffc0dc','#a8ecff','#fff']});
  chars(c,t<3?'つまずいた経路は、':'何度でも、引き直せる。',t<3?500:570,300,F.kai(80),'#fff',t%3-.15,{d:.05,sh:'rgba(140,200,255,1)',st:[['rgba(60,40,130,.8)',12]]})}],
[66,69,(c,t,T)=>{c.fillStyle='#fff';c.fillRect(0,0,1920,1080);const P=[['happy','mug',['#ffd9a0','#ff9d7a'],0],['tsun','stand',['#a9d8ff','#6f9ff0'],-.5],['dere','shy',['#ffc6da','#f27ba3'],.3]];
  P.forEach(([x,po,g,yw],i)=>{const e=out((t-i*.375)/.35);if(e<=0)return;const o=(i%2?1:-1)*(1-e)*1100,x0=i*640;c.save();c.beginPath();c.moveTo(x0+70+8,o);c.lineTo(x0+710-8,o);c.lineTo(x0+570-8,1080+o);c.lineTo(x0-70+8,1080+o);c.closePath();c.clip();c.fillStyle=grad(c,g);c.fillRect(x0-100,0,900,1080);dots(c,T,'#fff',.28);
    taki(c,x0+320,430+o,1.5+.05*t,T+i,{exp:x,pose:po,yaw:yw,tilt:(i-1)*.07,blink:blink(T+i),glow:'#fff',glowW:18,wind:{x:.2}});c.restore()});
  ['笑って、','拗ねて、','照れて。'].forEach((s,i)=>txt(c,s,320+i*640-60,960,F.dela(94),'#fff',{s:Math.max(.01,back((t-.25-i*.375)/.3)),st:[['#7a2436',26]],rot:-.05}))}],
[69,72,(c,t,T)=>{bg(c,'#ffe9ee','#ffc7d4');glow(c,300,200,900,'rgba(255,245,210,.9)');taki(c,960,390+t*8,3.1+t*.05,T,{exp:t<1.9?'tear':'happy',pose:'stand',yaw:.05,tilt:.05,shake:1.2,wind:{x:.2,a:1.4}});sparkles(c,T,18,8,'#fffbe6');petals(c,T,26,{vx:-160,big:2.6});
  if(t>1.0)chars(c,'本当に、おめでとう。',960,930,F.kai(94),'#fff',t-1.0,{st:[['#d8557a',24]],d:.055,ls:6})}],
[72,78,(c,t,T)=>{const z=t<3?1:1.0+.08*ez((t-3)/3);c.save();cam(c,1100,560-t*14,1.08*z,.02*Math.sin(T));c.drawImage(skySet(),-250,-250,2500,1500);c.restore();c.save();c.globalAlpha=ez((t-2.4)/1.6);c.drawImage(skyDay(),-200,-180-t*8,2400,1400);c.restore();rays(c,960,620,22,.12+.1*(t/6),'#fff7d8',T*.15);glow(c,960,520,900,'rgba(255,240,200,.8)',.6+.3*pulse(T));
  const L=ez((t-2.4)/1.6),mixc=(a,b)=>`rgb(${a.map((v,i)=>v+(b[i]-v)*L|0)})`;const e=out(t/.6);
  taki(c,960,(1-e)*400+330,(1.12+.05*t)*(1+.012*pulse(T)),T,{pose:t<3?'stand':'fly',exp:t<1.5?'calm':t<3?'smile':'happy',blink:1,full:1,wind:{x:.35*Math.sin(T*1.3),a:2.6},tint:[mixc([255,242,230],[255,255,255]),mixc([240,195,205],[255,255,255])],rim:'#fff3c8',rimW:9});
  petals(c,T,170,{vx:-260,vy:-1.6,big:2.6,seed:12});sparkles(c,T,24,3);
  if(t<3)chars(c,'この実験の、結論は──',960,900,F.kai(84),'#fff',t-.4,{d:.08,ls:6,st:[['#8c3f73',20]]});
  if(t>5.4){c.fillStyle=`rgba(255,255,255,${inn((t-5.4)/.6)})`;c.fillRect(0,0,1920,1080)}}],
[78,82.5,(c,t,T)=>{c.save();cam(c,1000,560,1.1-.02*t);c.drawImage(skyDay(),-250,-300);c.fillStyle=grad(c,['#bfe0a0','#8cc58a'],0,800,0,1200);c.beginPath();c.moveTo(-300,980);c.quadraticCurveTo(960,720,2300,960);c.lineTo(2300,1500);c.lineTo(-300,1500);c.fill();putTree(c,'a',330,1040,1330);putTree(c,'b',1790,980,1150,1);c.fillStyle='#a3d08f';for(const[x,y]of[[330,1040],[1790,980]])for(let i=-6;i<7;i++){c.beginPath();c.moveTo(x+i*13-9,y+12);c.lineTo(x+i*13+(i%3)*5,y-26-(i*i%5)*4);c.lineTo(x+i*13+9,y+12);c.fill()}
  const tn=1.5,f=t<tn?1:clamp((t-tn)/.32),sx=t<tn?1:Math.max(.4,Math.abs(Math.cos(f*Math.PI))),front=t>tn+.16;
  taki(c,1040,front?410:410,1.02+.03*Math.max(0,t-tn),T,{back:!front,sx,full:1,pose:'stand',exp:t>3?'happy':'smile',tilt:front?.06*out((t-tn)/.6):0,blink:t>2&&t<3?blink(T+.6):1,yaw:-.12,wind:{x:t>tn?1.0*Math.exp(-(t-tn)*1.6)+.15:.25,a:1.5},rim:'#fff6d8'});c.restore();
  petals(c,T,90,{vx:-240,big:2.2});{const g=Math.exp(-Math.pow((t-tn-.16)/.09,2));if(g>.02){c.fillStyle=`rgba(255,246,248,${g*.85})`;c.fillRect(0,0,1920,1080)}}if(t>2.3)chars(c,'「……待ってたよ、キミ。」',960,955,F.kai(76),'#fff',t-2.3,{st:[['#d8557a',22]],d:.05})}],
[82.5,90,(c,t,T)=>{c.save();cam(c,1130,600-t*5,1.05);c.drawImage(skyDay(),-150,-150);c.restore();rays(c,640,450,18,.13,'#fff',T*.08);putTree(c,'b',1790,1130,1280,1);
  const e=out(t/.7);taki(c,1500+(1-e)*600,430,1.38,T,{exp:t>4.5?'happy':'smug',pose:t>4.5?'reach':'tube',blink:blink(T+1),yaw:-.35,tilt:.06,wind:{x:.25,a:1.3},glow:'#fff',glowW:22});petals(c,T,70,{vx:-150});logo(c,t-.1,T,690,420,.98);
  const m=ez((t-1.9)/.4);if(m>0){const pr=t>4.5,fl=pr?(Math.sin((t-4.5)*16)>0&&t<5.1?.4:1):.72+.28*Math.sin(T*5);c.save();c.globalAlpha=m;c.fillStyle='rgba(255,255,255,.9)';c.strokeStyle='#c43d55';c.lineWidth=6;c.beginPath();c.roundRect(430,775,520,104,52);if(pr)c.fillStyle='#c43d55';c.fill();c.stroke();txt(c,'START',690,829,F.dela(60),pr?'#fff':'#c43d55',{a:fl,ls:12});txt(c,'── 今日の実験を、はじめよう ──',690,938,F.zen(34),'#8f2140',{st:[['#fff',12]]});c.restore()}
  if(t>6.1){c.fillStyle=`rgba(255,255,255,${ez((t-6.1)/1.2)})`;c.fillRect(0,0,1920,1080)}}]
];
// ---------- 仕上げ ----------
const blm=document.createElement('canvas');blm.width=480;blm.height=270;const bx=blm.getContext('2d');
const SOFT={3:1,36:1,42:1},WIPE={24:'#17335f',30:'#fff',60:'#25246b',66:'#fff'};
function renderAt(T){T=Math.min(T,89.999);const S=CUT.find(q=>T>=q[0]&&T<q[1]),t=T-S[0],c=X;c.setTransform(CW/1920,0,0,CW/1920,0,0);c.globalAlpha=1;c.globalCompositeOperation='source-over';c.filter='none';c.clearRect(0,0,1920,1080);c.save();S[2](c,t,T);c.restore();
  // ブルーム
  bx.globalCompositeOperation='copy';bx.filter='blur(7px)';bx.drawImage(cv,0,0,480,270);bx.filter='none';c.save();c.globalCompositeOperation='soft-light';c.globalAlpha=.35;c.drawImage(blm,0,0,1920,1080);c.globalCompositeOperation='screen';c.globalAlpha=.10;c.drawImage(blm,0,0,1920,1080);c.restore();
  // つなぎ
  if(S[0]&&SOFT[S[0]]){c.fillStyle=`rgba(20,12,36,${1-ez(t/.5)})`;c.fillRect(0,0,1920,1080)}
  else if(WIPE[S[0]]){const k=t/.3;if(k<1){c.fillStyle=WIPE[S[0]];for(let i=0;i<9;i++){const w=260*(1-clamp(k*1.6-i*.07));c.save();c.transform(1,0,-.3,1,0,0);c.fillRect(i*260+260-w,0,w+1,1080);c.restore()}}}
  else if(S[0]&&S[0]!=78){const f=Math.exp(-t*(S[0]==48||S[0]==6?4:9));if(f>.02){c.fillStyle=`rgba(255,255,255,${f})`;c.fillRect(0,0,1920,1080)}}
  else if(S[0]==78){c.fillStyle=`rgba(255,255,255,${1-ez(t/.8)})`;c.fillRect(0,0,1920,1080)}
  if(T<1){c.fillStyle=`rgba(5,5,18,${1-ez(T)})`;c.fillRect(0,0,1920,1080)}
}
window.ready=Promise.all(['900 20px ZenJ','900 20px ZenL','500 20px ZenJ','500 20px ZenL','700 20px KaiJ','700 20px KaiL','20px DelaJ','20px DelaL'].map(f=>document.fonts.load(f,'合A'))).then(r=>r.every(x=>x.length));
if(!Q.has('render'))ready.then(()=>{const s=performance.now();(function f(){renderAt((performance.now()-s)/1000%90);requestAnimationFrame(f)})()});
