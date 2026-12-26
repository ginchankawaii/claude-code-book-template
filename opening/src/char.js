// 早瀬タキの立ち絵リグ。頭の中心が原点、顎が y=120 付近、全身は y=1290 付近まで。
const TAU=Math.PI*2, clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), lerp=(a,b,t)=>a+(b-a)*t;
const HAIR={hi:'#e6b07a',l:'#c98a55',m:'#a9663d',d:'#7c4526',o:'#55291a'};
const SKIN={l:'#ffeadb',m:'#fbd3bb',d:'#eeb09a',o:'#a85a4a'};
const COAT={l:'#fffdf8',m:'#e6e2ea',d:'#c4bfd2',o:'#6c5a6e'};

const EXP={ // o:目の開き b:眉の高さ a:眉の角度 m:口 bl:頬
  smug:{o:.6,b:0,a:.12,m:'smug',bl:.35}, smile:{o:1,b:-3,a:0,m:'smile',bl:.5},
  dere:{o:.86,b:-6,a:-.22,m:'shy',bl:1}, kira:{o:1.1,b:-10,a:-.05,m:'open',bl:.7,star:1},
  tsun:{o:.72,b:5,a:.32,m:'pout',bl:.75}, happy:{o:0,b:-8,a:-.05,m:'open',bl:.85,arc:1},
  sad:{o:.78,b:-2,a:-.35,m:'small',bl:.3}, tear:{o:.9,b:-4,a:-.32,m:'smile',bl:.8,tear:1},
  calm:{o:0,b:0,a:0,m:'smile',bl:.3}, serious:{o:.95,b:4,a:.22,m:'line',bl:.15},
};

let LW=1;
function shape(c,fill,stroke,w,fn){w*=LW;c.beginPath();fn(c);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.lineJoin=c.lineCap='round';c.stroke()}}
function lockPath(c,ax,ay,bx,by,tx,ty,bend){ // 根元AB→毛先T、bendでS字
  const nx=-(ty-(ay+by)/2),ny=tx-(ax+bx)/2,l=Math.hypot(nx,ny)||1,ux=nx/l*bend,uy=ny/l*bend;
  c.moveTo(ax,ay);
  c.bezierCurveTo(lerp(ax,tx,.3)+ux*1.2,lerp(ay,ty,.36)+uy,lerp(ax,tx,.72)+ux*.7,lerp(ay,ty,.8)+uy*.7,tx,ty);
  c.bezierCurveTo(lerp(bx,tx,.55)+ux*.7,lerp(by,ty,.74)+uy*.7,lerp(bx,tx,.1)+ux*1.2,lerp(by,ty,.34)+uy,bx,by);
}
function hlock(c,fill,w,...a){ // 毛束: 塗り+片側の影+毛流れの線
  shape(c,fill,HAIR.o,w,()=>lockPath(c,...a));const[ax,ay,bx,by,tx,ty,k]=a;
  c.save();c.beginPath();lockPath(c,...a);c.clip();c.globalAlpha*=.3;shape(c,HAIR.d,0,0,()=>{c.moveTo(tx,ty);lockPath(c,lerp(ax,bx,.6),ay,bx,by,tx,ty,k)});
  c.globalAlpha*=1.5;c.strokeStyle=HAIR.d;c.lineWidth=1.5*LW;c.beginPath();const n=Math.sign(ty-ay)*-k*1.1;c.moveTo(lerp(ax,bx,.34),lerp(ay,ty,.12));c.quadraticCurveTo(lerp(lerp(ax,bx,.38),tx,.5)+n*.9,lerp(ay,ty,.52),lerp(ax,tx,.86),lerp(ay,ty,.8));c.stroke();c.restore();
}
function hairGrad(c,y0,y1,dark){const g=c.createLinearGradient(0,y0,0,y1);
  if(dark){g.addColorStop(0,'#6e3c24');g.addColorStop(1,'#8d5232')}
  else{g.addColorStop(0,HAIR.m);g.addColorStop(.55,'#b06d42');g.addColorStop(1,HAIR.l)}return g}

function eye(c,s,x,y,sc,e,p,t){ // s=-1左 1右(画面)
  c.save();c.translate(x,y);c.scale(sc*s,1); // 目尻が+x
  const o=e.o*(p.blink??1);
  if(o<.12){
    c.strokeStyle='#4a2020';c.lineCap='round';c.lineWidth=5.5;c.beginPath();
    if(e.arc){c.moveTo(-25,13);c.quadraticCurveTo(0,-21,28,11)}else{c.moveTo(-25,5);c.quadraticCurveTo(2,24,29,5);c.moveTo(24,10);c.lineTo(33,13)}
    c.stroke();c.restore();return}
  const top=lerp(24,-31,Math.min(1,o))-(o>1?4:0), ti=lerp(20,-14,Math.min(1,o)),bot=27;
  const lid=()=>{c.moveTo(-26,ti+13);c.bezierCurveTo(-20,top-1,6,top-7,24,top+15);c.quadraticCurveTo(30,top+23,31,ti+15)};
  c.save();c.beginPath();lid();c.bezierCurveTo(29,bot-4,14,bot+4,0,bot+2);c.bezierCurveTo(-13,bot+1,-23,bot-9,-26,ti+13);c.closePath();
  c.fillStyle='#fffaf8';c.fill();c.clip();
  const gx=(p.gx||0)*s*7,gy=(p.gy||0)*5;
  c.save();c.translate(1+gx,-1+gy);
  let g=c.createLinearGradient(0,-31,0,31);g.addColorStop(0,'#4d0a1d');g.addColorStop(.42,'#a51c38');g.addColorStop(.75,'#e4485f');g.addColorStop(1,'#ffa48f');
  shape(c,g,'#3f0a18',3,()=>c.ellipse(0,0,21.5,30,0,0,TAU));
  c.globalCompositeOperation='screen';g=c.createRadialGradient(0,19,2,0,17,22);g.addColorStop(0,'rgba(255,190,130,.75)');g.addColorStop(1,'rgba(255,120,90,0)');
  shape(c,g,0,0,()=>c.ellipse(0,15,18,14,0,0,TAU));c.globalCompositeOperation='source-over';
  shape(c,'#2c0510',0,0,()=>c.ellipse(0,-1,8.5,13,0,0,TAU));
  c.strokeStyle='rgba(255,170,150,.4)';c.lineWidth=1.4;for(let i=0;i<9;i++){const a=.3+i*.32;c.beginPath();c.moveTo(Math.cos(a)*11,Math.sin(a)*16);c.lineTo(Math.cos(a)*18,Math.sin(a)*26);c.stroke()}
  c.restore();
  c.fillStyle='rgba(90,30,60,.32)';c.beginPath();lid();c.lineTo(31,top-25);c.lineTo(-30,top-25);c.closePath();c.save();c.translate(0,9);c.beginPath();c.moveTo(-28,ti+12);c.bezierCurveTo(-20,top-1,6,top-7,24,top+15);c.lineTo(36,top-40);c.lineTo(-36,top-40);c.fill();c.restore();
  c.scale(s,1);c.fillStyle='#fff'; const j=(p.shake||0)*Math.sin(t*30);
  c.beginPath();c.ellipse(-9+gx*s+j,-11+gy,7.5,9.5,-.25,0,TAU);c.fill();
  c.beginPath();c.ellipse(10+gx*s-j,12+gy,4.2,5,0,0,TAU);c.fill();
  c.beginPath();c.arc(-7+gx*s,14+gy,2,0,TAU);c.fill();
  if(e.star||e.tear){c.fillStyle='rgba(255,255,255,.85)';c.beginPath();c.ellipse(0,24,14+j,4,0,0,TAU);c.fill()}
  c.restore();
  // 上まつげ
  c.fillStyle='#3b1717';c.beginPath();c.moveTo(-29,ti+17);c.bezierCurveTo(-23,top-6,5,top-14,26,top+7);c.lineTo(38,top+7);c.lineTo(32,top+15);c.lineTo(40,top+18);c.lineTo(32,ti+18);
  c.bezierCurveTo(29,top+20,20,top+4,4,top-1);c.bezierCurveTo(-10,top-2,-20,top+8,-29,ti+17);c.fill();
  c.strokeStyle='#7c3f36';c.lineWidth=2;c.beginPath();c.moveTo(18,bot+1);c.quadraticCurveTo(5,bot+5,-7,bot+3);c.stroke();
  c.strokeStyle='rgba(150,80,70,.6)';c.lineWidth=2;c.beginPath();c.moveTo(-17,top-7);c.quadraticCurveTo(6,top-19,26,top-3);c.stroke();
  c.restore();
}
function mouth(c,m,x,y,talk){
  c.save();c.translate(x,y);c.strokeStyle='#8f3d38';c.lineWidth=3.2;c.lineCap=c.lineJoin='round';c.beginPath();
  if(m=='smile'){c.moveTo(-15,-2);c.quadraticCurveTo(0,10,15,-2);c.stroke()}
  else if(m=='smug'){c.moveTo(-17,1);c.quadraticCurveTo(-4,9,8,3);c.quadraticCurveTo(15,0,18,-7);c.stroke()}
  else if(m=='pout'){c.moveTo(-10,4);c.quadraticCurveTo(0,-7,10,4);c.stroke()}
  else if(m=='line'){c.moveTo(-10,0);c.lineTo(10,0);c.stroke()}
  else if(m=='small'){shape(c,'#a8454b','#8f3d38',2.5,()=>c.ellipse(0,1,6,4.5,0,0,TAU))}
  else if(m=='shy'){c.moveTo(-13,0);c.quadraticCurveTo(-7,7,0,1);c.quadraticCurveTo(7,7,13,0);c.stroke()}
  else if(m=='open'){const h=25*(talk??1);c.moveTo(-20,-5);c.quadraticCurveTo(0,1,20,-5);c.bezierCurveTo(17,h*.75,8,h,0,h);c.bezierCurveTo(-8,h,-17,h*.75,-20,-5);c.closePath();
    c.fillStyle='#8e2c3a';c.fill();c.save();c.clip();c.fillStyle='#f48a8d';c.beginPath();c.ellipse(0,h,13,10,0,0,TAU);c.fill();c.fillStyle='#fff';c.beginPath();c.moveTo(-17,-6);c.quadraticCurveTo(0,0,17,-6);c.lineTo(14,1);c.quadraticCurveTo(0,6,-14,1);c.fill();c.restore();c.stroke()}
  c.restore();
}

function tube(c,x,y,r,s,col,t){ // 試験管
  c.save();c.translate(x,y);c.rotate(r);c.scale(s,s);
  const p=()=>{c.moveTo(-12,-60);c.lineTo(-12,48);c.arc(0,48,12,Math.PI,0,true);c.lineTo(12,-60)};
  c.beginPath();p();c.fillStyle='rgba(225,245,255,.55)';c.fill();
  c.save();c.clip();const g=c.createLinearGradient(0,-15,0,60);g.addColorStop(0,col[0]);g.addColorStop(1,col[1]);c.fillStyle=g;c.fillRect(-14,-14+Math.sin(t*3)*2,28,90);
  c.fillStyle='rgba(255,255,255,.75)';for(let i=0;i<5;i++){c.beginPath();c.arc(Math.sin(i*4)*7,52-((t*28+i*15)%62),2+i%3,0,TAU);c.fill()}c.restore();
  c.strokeStyle='#8794ab';c.lineWidth=2.6;c.beginPath();p();c.stroke();shape(c,'rgba(240,250,255,.9)','#8794ab',2.4,()=>c.roundRect(-16,-66,32,8,4));
  c.fillStyle='rgba(255,255,255,.8)';c.fillRect(-8,-50,3.5,90);c.restore();
}
function limb(c,pts,w0,w1,fill,o,shade){ // 肩→肘→手首の袖
  const [A,B,C]=pts,dr=(ex,col)=>{c.strokeStyle=c.fillStyle=col;c.lineCap=c.lineJoin='round';
    const seg=(P,Q,a,b)=>{const n=Math.atan2(Q[1]-P[1],Q[0]-P[0])+Math.PI/2,x=Math.cos(n),y=Math.sin(n);a=a/2+ex;b=b/2+ex;
      c.beginPath();c.moveTo(P[0]+x*a,P[1]+y*a);c.lineTo(Q[0]+x*b,Q[1]+y*b);c.lineTo(Q[0]-x*b,Q[1]-y*b);c.lineTo(P[0]-x*a,P[1]-y*a);c.fill()};
    const mid=(w0+w1)/2-3;seg(A,B,w0,mid);seg(B,C,mid,w1);
    c.beginPath();c.arc(A[0],A[1],w0/2+ex,0,TAU);c.fill();c.beginPath();c.arc(B[0],B[1],mid/2+ex,0,TAU);c.fill();
    const n=Math.atan2(C[1]-B[1],C[0]-B[0]);c.save();c.translate(C[0],C[1]);c.rotate(n);c.beginPath();c.ellipse(0,0,8+ex,w1/2+ex,0,0,TAU);c.fill();c.restore()};
  dr(3,o);dr(0,fill);
  c.strokeStyle=shade;c.lineWidth=w0*.2;c.globalAlpha=.65;const n=Math.atan2(B[1]-A[1],B[0]-A[0])+Math.PI/2,k=(C[0]<A[0]?1:-1)*w0*.3;
  c.beginPath();c.moveTo(A[0]+Math.cos(n)*k,A[1]+Math.sin(n)*k+15);c.quadraticCurveTo(B[0]+Math.cos(n)*k,B[1]+Math.sin(n)*k,lerp(B[0],C[0],.8),lerp(B[1],C[1],.8)+w1*.24);c.stroke();c.globalAlpha=1;
  c.strokeStyle=o;c.lineWidth=2;for(const q of[.1,.24]){const x=lerp(B[0],C[0],q),y=lerp(B[1],C[1],q);c.beginPath();c.moveTo(x-8,y-8);c.quadraticCurveTo(x+4,y-3,x+10,y+9);c.stroke()}
}
function finger(c,x,y,a,l,w){c.save();c.translate(x,y);c.rotate(a);shape(c,SKIN.l,SKIN.o,2.2,()=>c.roundRect(-w/2,-l,w,l+w*.4,w/2));c.restore()}
function hand(c,kind,x,y,a,s=1){
  c.save();c.translate(x,y);c.rotate(a);c.scale(s,1);
  if(kind=='open'){ // 手のひら(上向き)
    finger(c,-19,-14,-.95,30,12);
    for(const[i,l]of[[-1.5,37],[-.5,43],[.5,40],[1.5,31]])finger(c,i*10.5,-33,i*.13,l,11.5);
    shape(c,SKIN.l,0,0,()=>c.roundRect(-21,-42,42,48,15));c.strokeStyle=SKIN.o;c.lineWidth=2.2;c.beginPath();c.moveTo(-21,-22);c.lineTo(-18,8);c.moveTo(21,-32);c.quadraticCurveTo(22,-10,16,8);c.stroke();
    c.strokeStyle='rgba(200,110,90,.5)';c.beginPath();c.moveTo(-8,-34);c.quadraticCurveTo(-2,-18,-12,-4);c.moveTo(18,-26);c.quadraticCurveTo(4,-29,-4,-20);c.stroke();
  }else if(kind=='tips'){for(const[i,l]of[[-1.5,12],[-.5,17],[.5,16],[1.5,11]])finger(c,i*10.5,-2,i*.1,l,11.5)}
  else if(kind=='point'){finger(c,-9,-22,-.05,40,12);shape(c,SKIN.l,SKIN.o,2.2,()=>c.roundRect(-20,-28,40,36,14));for(let i=0;i<3;i++)shape(c,SKIN.l,SKIN.o,2,()=>c.roundRect(-3+i*8,-30+i*2,11,22,5));finger(c,-16,-6,.9,24,12)}
  else if(kind=='hold'){shape(c,SKIN.l,SKIN.o,2.2,()=>c.roundRect(-20,-32,40,42,14));for(let i=0;i<4;i++)shape(c,SKIN.l,SKIN.o,2,()=>c.roundRect(-21,-34+i*10,27,11,5.5));finger(c,14,-8,-.5,27,12)}
  c.restore();
}
const POSE={ // L/R=画面左/右の腕 [肘,手首], h=手の形, ha=手の角度
  stand:{L:[[-150,330],[-128,470]],R:[[150,330],[128,470]],hl:'tips',hr:'tips',la:Math.PI-.1,ra:Math.PI+.1},
  tube:{L:[[-150,330],[-100,450]],R:[[168,322],[142,205]],hl:'tips',hr:'hold',la:2.8,ra:-.05,tube:1},
  reach:{L:[[-155,325],[-130,460]],R:[[190,255],[210,130]],hl:'tips',hr:'open',la:Math.PI,ra:.12},
  point:{L:[[-160,320],[-95,390]],R:[[178,318],[166,186]],hl:'tips',hr:'point',la:2.2,ra:-.05},
  fly:{L:[[-205,235],[-290,165]],R:[[205,235],[290,150]],hl:'open',hr:'open',la:-.75,ra:.75},
  shy:{L:[[-142,330],[-26,318]],R:[[142,330],[26,322]],hl:'tips',hr:'tips',la:1.3,ra:-1.3},
  mug:{L:[[-150,335],[-34,268]],R:[[150,335],[34,268]],hl:'tips',hr:'tips',la:.9,ra:-.9,mug:1},
};

function drawBackHair(c,t,w,yaw){
  const g=hairGrad(c,-120,300,1),B=[[-60,-155,300],[-95,-128,262],[-30,-92,318],[-5,-45,292],[25,8,322],[45,58,296],[70,104,316],[95,140,268],[60,165,292]];
  shape(c,g,HAIR.o,3,()=>{c.moveTo(-116,-20);c.bezierCurveTo(-150,80,-140,150,-138,210);c.lineTo(138,210);c.bezierCurveTo(140,150,150,80,116,-20);c.closePath()});
  B.forEach(([r,x,y],i)=>{const s=Math.sin(t*2.1+i*.8)*7*w.a+w.x*(28+i%3*9);hlock(c,g,2.6,r-42-yaw*8,60,r+42-yaw*8,60,x+s-yaw*10,y+Math.cos(t*1.7+i)*3-Math.abs(w.x)*20,(i%2?16:-16))});
  c.fillStyle=g;c.fillRect(-120,30,240,60);c.fillRect(-94,-70,188,130);c.fillRect(-107,-46,214,100);
}
function drawBody(c,t,p,yaw){
  const br=Math.sin(t*1.9)*2, pose=POSE[p.pose||'stand'];c.save();c.translate(0,br);
  const w=p.wind.x,cg=c.createLinearGradient(-130,0,130,0);cg.addColorStop(0,COAT.m);cg.addColorStop(.35,COAT.l);cg.addColorStop(.75,COAT.l);cg.addColorStop(1,COAT.m);
  if(p.full){ // コートの裏
    shape(c,'#aaa3bd',COAT.o,3,()=>{c.moveTo(-88,400);c.bezierCurveTo(-120,560,-150+w*50,700,-165+w*90,840);c.quadraticCurveTo(0+w*60,870,165+w*90,835);c.bezierCurveTo(150+w*50,700,120,560,88,400);c.closePath()});
    for(const s of[-1,1]){ // 脚
      const k=(p.walk?Math.sin(p.walk+(s>0?Math.PI:0)):0),up=Math.max(0,k)*46,f=p.float?(s>0?70:0):0;
      const lg=c.createLinearGradient(s*40-34,0,s*40+34,0);lg.addColorStop(0,'#3a2a37');lg.addColorStop(.45,'#5d4757');lg.addColorStop(1,'#35252f');
      const fy=1245-up-f, fx=s*(p.float?34:40)+(p.float?-s*4:0);
      shape(c,lg,'#241820',2.8,()=>{c.moveTo(s*42-39,640);c.bezierCurveTo(s*40-38,820,fx-27,900-up*.5,fx-25,960-up*.7);c.bezierCurveTo(fx-31,1050-up,fx-19,1160-up,fx-14,fy);c.lineTo(fx+14,fy);c.bezierCurveTo(fx+19,1160-up,fx+31,1050-up,fx+25,960-up*.7);c.bezierCurveTo(fx+27,900-up*.5,s*40+38,820,s*42+39,640);c.closePath()});
      shape(c,'#7d3b2c','#3a1812',3,()=>{c.moveTo(fx-20,fy-18);c.bezierCurveTo(fx-30,fy+10,fx-30+s*6,fy+46,fx+s*4,fy+48);c.bezierCurveTo(fx+30+s*6,fy+46,fx+30,fy+10,fx+20,fy-18);c.quadraticCurveTo(fx,fy+4,fx-20,fy-18)});
      c.fillStyle='rgba(255,210,180,.45)';c.beginPath();c.ellipse(fx+s*4-5,fy+27,7,9,0,0,TAU);c.fill();
    }
  }
  // 首
  shape(c,SKIN.m,SKIN.o,2.6,()=>{c.moveTo(-27+yaw*4,92);c.lineTo(-29,158);c.quadraticCurveTo(0,200,29,158);c.lineTo(27+yaw*4,92)});
  c.fillStyle='rgba(215,120,105,.5)';c.beginPath();c.moveTo(-26,100);c.lineTo(-27,128);c.quadraticCurveTo(4,160,27,126);c.lineTo(26,100);c.fill();
  // ブラウス
  const bg=c.createLinearGradient(-70,0,80,0);bg.addColorStop(0,'#e9d9d2');bg.addColorStop(.4,'#fff6ee');bg.addColorStop(1,'#eadad5');
  shape(c,bg,'#8b6a68',2.6,()=>{c.moveTo(-34,150);c.lineTo(-92,190);c.bezierCurveTo(-88,300,-76,350,-64,425);c.lineTo(64,425);c.bezierCurveTo(76,350,88,300,92,190);c.lineTo(34,150);c.quadraticCurveTo(0,186,-34,150)});
  c.strokeStyle='rgba(150,110,110,.55)';c.lineWidth=2;c.beginPath();c.moveTo(0,215);c.lineTo(0,420);c.moveTo(-46,268);c.quadraticCurveTo(-36,300,-44,338);c.moveTo(46,268);c.quadraticCurveTo(36,300,44,338);c.stroke();
  c.fillStyle='#c79a72';for(let i=0;i<4;i++){c.beginPath();c.arc(7,268+i*40,4,0,TAU);c.fill()}
  // スカート
  const sk=c.createLinearGradient(-110,0,120,0);sk.addColorStop(0,'#5b2f2b');sk.addColorStop(.4,'#8a4a3e');sk.addColorStop(1,'#532a28');
  shape(c,sk,'#35171a',3,()=>{c.moveTo(-66,412);c.bezierCurveTo(-100,480,-112,580,-122+w*20,690);c.quadraticCurveTo(w*20,722,122+w*20,690);c.bezierCurveTo(112,580,100,480,66,412);c.closePath()});
  c.strokeStyle='rgba(45,15,20,.5)';c.lineWidth=3;for(const x of[-60,-22,20,60]){c.beginPath();c.moveTo(x*.6,440);c.quadraticCurveTo(x*.95,560,x*1.2+w*20,698);c.stroke()}
  shape(c,'#3f1f20','#2a1215',2,()=>c.roundRect(-68,408,136,20,5));shape(c,'#e0b45c','#7d5a22',2,()=>c.roundRect(-13,406,26,24,4));
  // 襟とリボン
  for(const s of[-1,1])shape(c,'#fffaf4','#8b6a68',2.6,()=>{c.moveTo(s*2,184);c.lineTo(s*31,142);c.lineTo(s*56,172);c.lineTo(s*26,214);c.closePath()});
  const rs=Math.sin(t*2.4)*4+w*16;
  for(const s of[-1,1]){shape(c,'#a92a44','#5e1022',2.6,()=>{c.moveTo(s*2,205);c.lineTo(s*8+rs,283);c.lineTo(s*22+rs,268);c.lineTo(s*32+rs,277);c.lineTo(s*12,203)});
    shape(c,'#c93f58','#5e1022',2.6,()=>{c.moveTo(0,202);c.bezierCurveTo(s*18,176,s*48,178,s*50,192);c.bezierCurveTo(s*52,215,s*46,232,s*40,230);c.bezierCurveTo(s*24,226,s*10,216,0,204)});
    c.strokeStyle='#8c1f37';c.lineWidth=2;c.beginPath();c.moveTo(s*8,203);c.quadraticCurveTo(s*24,197,s*36,202);c.stroke()}
  shape(c,'#dd566c','#5e1022',2.6,()=>c.roundRect(-10,192,20,23,7));
  // 白衣
  const L=p.full?830:900;
  for(const s of[-1,1]){const k=w*85+(p.walk?Math.sin(p.walk*1+s)*10:0)+Math.sin(t*2+s)*4*p.wind.a, sp=p.float?s*70:0;
    shape(c,cg,COAT.o,3.2,()=>{c.moveTo(s*38,146);c.bezierCurveTo(s*72,162,s*108,166,s*122,200);c.bezierCurveTo(s*124,300,s*90,350,s*88,415);c.bezierCurveTo(s*112,560,s*142+k*.5+sp*.6,700,s*158+k+sp,L);
      c.quadraticCurveTo(s*110+k+sp,L+24,s*62+k+sp,L+6);c.bezierCurveTo(s*66+k*.4,650,s*50,500,s*50,405);c.bezierCurveTo(s*56,320,s*72,260,s*38,146)});
    c.fillStyle='rgba(150,140,180,.28)';c.beginPath();c.moveTo(s*122,215);c.bezierCurveTo(s*122,300,s*90,350,s*88,415);c.bezierCurveTo(s*112,560,s*140+k*.5+sp*.6,700,s*156+k+sp,L);c.lineTo(s*128+k+sp,L+8);c.bezierCurveTo(s*104,660,s*74,520,s*72,412);c.bezierCurveTo(s*76,350,s*106,300,s*104,225);c.fill();
    c.strokeStyle='rgba(110,95,130,.5)';c.lineWidth=2.2;c.beginPath();c.moveTo(s*92,440);c.quadraticCurveTo(s*92,560,s*112+k*.6+sp*.7,740);c.stroke();
    // ラペル
    shape(c,'#fff',COAT.o,2.8,()=>{c.moveTo(s*36,143);c.lineTo(s*60,150);c.lineTo(s*88,212);c.lineTo(s*70,224);c.lineTo(s*82,240);c.quadraticCurveTo(s*66,310,s*52,372);c.quadraticCurveTo(s*66,250,s*36,143)});
    shape(c,0,COAT.o,2.4,()=>{c.moveTo(s*70,470);c.lineTo(s*103,464);c.moveTo(s*70,470);c.lineTo(s*75,535);c.lineTo(s*109,528)});
  }
  tube(c,84,262,.06,.5,['#9be8ff','#58b7f0'],t);tube(c,99,266,.12,.46,['#ffd0de','#ff6f9b'],t+1);
  shape(c,'#fdfbf8',COAT.o,2.4,()=>c.roundRect(68,276,42,46,5));
  // 腕
  for(const[s,k,h,a]of[[-1,'L',pose.hl,pose.la],[1,'R',pose.hr,pose.ra]]){
    const sh=[s*104,204],E=pose[k][0].slice(),W=pose[k][1].slice(),b=Math.sin(t*2.2+s)*3;
    if(p.pose=='reach'&&s>0||p.pose=='fly'){W[1]+=b*2}
    if(p.walk&&(p.pose||'stand')=='stand'){const q=Math.sin(p.walk+(s>0?0:Math.PI))*24;W[1]-=Math.abs(q)*.6;W[0]+=q*.7}
    const n=Math.atan2(W[1]-E[1],W[0]-E[0]);
    if(p.pose=='tube'&&s>0)tube(c,W[0],W[1]-38,.08,1.15,['#ffc3d4','#f0486f'],t);
    if(p.pose=='mug'&&s<0){shape(c,'#c43d55','#6a1626',3,()=>c.roundRect(-34,206,68,76,[4,4,16,16]));shape(c,'#fff','',0,()=>c.roundRect(-18,232,36,24,4));c.fillStyle='#c43d55';c.font='700 16px sans-serif';c.textAlign='center';c.fillText('LAB',0,250);shape(c,'#4a2417','#6a1626',3,()=>c.ellipse(0,207,33,8,0,0,TAU))}
    const hx=W[0]+Math.cos(n)*4,hy=W[1]+Math.sin(n)*4;
    hand(c,h,hx,hy,h=='tips'?n+Math.PI/2:a,s);
    limb(c,[sh,E,W],50,h=='tips'?52:46,COAT.l,COAT.o,COAT.m);
  }
  c.restore();
}

function drawHead(c,t,p){
  const e=EXP[p.exp||'smile'],yaw=p.yaw||0,W=p.wind,D=yaw*15;
  const facePath=()=>{c.moveTo(-90+yaw*4,-40);c.bezierCurveTo(-93+yaw*3,10,-90+yaw*6,44,-74+yaw*8,72);c.bezierCurveTo(-54+yaw*8,98,-22+yaw*13,119,yaw*15,120);c.bezierCurveTo(22+yaw*13,119,54+yaw*8,98,74+yaw*8,72);c.bezierCurveTo(90+yaw*6,44,93+yaw*3,10,90+yaw*4,-40);c.bezierCurveTo(70,-120,-70,-120,-90+yaw*4,-40)};
  for(const s of[-1,1]){shape(c,SKIN.l,SKIN.o,2.6,()=>c.ellipse(s*91-yaw*7,28,12,23,s*-.15,0,TAU));}
  const fg=c.createLinearGradient(0,-60,0,120);fg.addColorStop(0,SKIN.m);fg.addColorStop(.4,SKIN.l);fg.addColorStop(1,'#ffe4d3');
  shape(c,fg,SKIN.o,2.8,facePath);
  // 前髪
  const sw=(i,k=1)=>Math.sin(t*2.3+i*.9)*3.2*W.a*k+W.x*12*k;
  const bangs=[[-104,-60,-86,40,-9],[84,132,86,42,9],[-88,-36,-62,-1,-10],[42,96,64,-3,11],[-56,-4,-33,5,-8],[10,58,37,3,9],[-24,26,4,12,7]].map(([a,b,x,y,k],i)=>[a+D*.4,-72,b+D*.4,-72,x+D*1.0+sw(i),y,k]);bangs[1][0]=60+D*.4;bangs[1][2]=104+D*.4;
  c.save();c.beginPath();facePath();c.clip();
  c.fillStyle='rgba(226,140,115,.42)';c.translate(4,13);for(const b of bangs){c.beginPath();lockPath(c,...b);c.fill()}c.fillRect(-120,-110,240,55);c.restore();
  // 頬
  for(const s of[-1,1]){const x=s*57+D*1.0,y=62;const g=c.createRadialGradient(x,y,0,x,y,27);g.addColorStop(0,`rgba(255,105,115,${.55*e.bl})`);g.addColorStop(1,'rgba(255,120,120,0)');c.save();c.beginPath();facePath();c.clip();c.fillStyle=g;c.fillRect(x-30,y-30,60,60);
    if(e.bl>.6){c.strokeStyle='rgba(225,70,85,.6)';c.lineWidth=2.2;for(let i=-1;i<2;i++){c.beginPath();c.moveTo(x+i*9+3,y-5);c.lineTo(x+i*9-3,y+5);c.stroke()}}c.restore()}
  // 鼻・口・目
  shape(c,'rgba(215,115,100,.75)',0,0,()=>{c.moveTo(D*1.6-1,58);c.lineTo(D*1.6+4,65);c.lineTo(D*1.6-3,65)});
  mouth(c,p.mouth||e.m,D*1.25,86,p.talk);
  eye(c,-1,-43+D*1.05,24,1-Math.max(0,-yaw)*.2,e,p,t);eye(c,1,43+D*1.05,24,1-Math.max(0,yaw)*.2,e,p,t);
  if(e.tear)for(const s of[-1,1]){const x=s*56+D,q=(t*.55+(s>0?.4:0))%1;c.fillStyle='rgba(235,250,255,.95)';c.strokeStyle='rgba(120,170,215,.9)';c.lineWidth=1.8;c.beginPath();c.moveTo(x,46+q*38);c.quadraticCurveTo(x+9,60+q*38,x,63+q*38);c.quadraticCurveTo(x-9,60+q*38,x,46+q*38);c.fill();c.stroke()}
  // 髪
  const hg=hairGrad(c,-150,70);
  for(const s of[-1,1])for(const[i,rx,rw,tx,ty,k]of[[0,100,15,118,205,14],[1,94,14,88,168,-12]]){
    hlock(c,hairGrad(c,-60,210),2.6,s*(rx-rw)-yaw*2,-30,s*(rx+rw)-yaw*2,-30,s*tx+sw(i+3*s,2.6)-yaw*4,ty,-s*k)}
  for(const b of bangs)hlock(c,hg,2.5,...b);
  const dome=()=>{c.moveTo(-117,30);c.bezierCurveTo(-132,-82,-84,-148,0,-148);c.bezierCurveTo(84,-148,132,-82,117,30);c.quadraticCurveTo(103,-10,98,-42);c.bezierCurveTo(70,-66,-70,-66,-98,-42);c.quadraticCurveTo(-103,-10,-117,30)};
  shape(c,hg,0,0,dome);
  c.strokeStyle=HAIR.o;c.lineWidth=3;c.beginPath();c.moveTo(-117,30);c.bezierCurveTo(-132,-82,-84,-148,0,-148);c.bezierCurveTo(84,-148,132,-82,117,30);c.stroke();
  // はねた毛
  for(const[x,y,bx,by,tx,ty,k]of[[-116,-22,-116,-54,-138,-14,8],[117,-12,115,-46,140,-2,-8],[-117,26,-118,-6,-137,48,8]])hlock(c,hg,2.4,x,y,bx,by,tx+W.x*7,ty+Math.sin(t*2+x)*2*W.a,k);
  // 天使の輪
  c.save();c.beginPath();dome();c.clip();
  c.fillStyle=HAIR.hi;for(let i=0;i<19;i++){const u=i/9-1,x=u*103+D*.6,y=-80+u*u*34,h=(1-Math.abs(u)*.55)*(11+[5,0,8,2][i%4]);if(i%7==5)continue;c.globalAlpha=.78;c.beginPath();c.moveTo(x-5.8,y-h*.35);c.quadraticCurveTo(x+u*3,y-h,x+5.8,y-h*.3);c.quadraticCurveTo(x+4+u*4,y+h*.5,x+1+u*6,y+h);c.quadraticCurveTo(x-5,y+h*.4,x-5.8,y-h*.35);c.fill()}
  c.globalAlpha=.35;c.strokeStyle=HAIR.d;c.lineWidth=2.2;for(const x of[-88,-60,-33,-10,16,40,66,92]){c.beginPath();c.moveTo(x*.18-D*.5,-154);c.quadraticCurveTo(x*.95,-128,x*1.02+D*.5,-46);c.stroke()}
  c.restore();
  // アホ毛
  const ah=Math.sin(t*3.1)*5+W.x*10;c.lineCap='round';for(const[q,l]of[[HAIR.o,12],[HAIR.m,7]]){c.strokeStyle=q;c.lineWidth=l;c.beginPath();c.moveTo(-3,-144);c.bezierCurveTo(-32+ah,-178,2+ah,-204,24+ah,-184);c.quadraticCurveTo(31+ah,-173,17+ah,-169);c.stroke()}
  // 眉
  c.globalAlpha=.85;c.strokeStyle='#6d3520';c.lineWidth=4.6;for(const s of[-1,1]){const x=s*43+D*1.05,y=-22+e.b;c.save();c.translate(x,y);c.scale(s,1);c.rotate(-e.a);c.beginPath();c.moveTo(-19,2);c.quadraticCurveTo(3,-8,22,1);c.stroke();c.restore()}c.globalAlpha=1;
  // ヘアピン(赤)
  c.save();c.translate(74+D*.6,-34);c.rotate(-.5);for(const y of[0,11])shape(c,'#e8536b','#7a1b2e',2,()=>c.roundRect(-15,y-3,30,7,3.5));c.restore();
}
function drawBack(c,t,p){ // 後ろ姿
  const w=p.wind.x;c.save();
  if(p.full)for(const s of[-1,1])shape(c,'#4a3645','#241820',3,()=>{c.moveTo(s*42-36,800);c.bezierCurveTo(s*40-28,1000,s*40-28,1080,s*40-14,1255);c.lineTo(s*40+16,1255);c.bezierCurveTo(s*40+28,1080,s*40+28,1000,s*42+36,800)}),shape(c,'#7d3b2c','#3a1812',3,()=>c.roundRect(s*40-23,1240,47,46,14));
  const g=c.createLinearGradient(-130,0,130,0);g.addColorStop(0,COAT.m);g.addColorStop(.5,COAT.l);g.addColorStop(1,COAT.m);
  shape(c,g,COAT.o,3.2,()=>{c.moveTo(-38,146);c.bezierCurveTo(-90,160,-118,168,-124,205);c.bezierCurveTo(-120,320,-98,360,-98,425);c.bezierCurveTo(-116,560,-142+w*40,700,-160+w*85,850);c.quadraticCurveTo(w*85,885,160+w*85,850);c.bezierCurveTo(142+w*40,700,116,560,98,425);c.bezierCurveTo(98,360,120,320,124,205);c.bezierCurveTo(118,168,90,160,38,146);c.closePath()});
  c.strokeStyle=COAT.d;c.lineWidth=3;c.beginPath();c.moveTo(0,430);c.quadraticCurveTo(w*20,650,w*75,868);c.moveTo(-60,450);c.quadraticCurveTo(-70,600,-90+w*60,840);c.moveTo(60,450);c.quadraticCurveTo(70,600,90+w*60,840);c.stroke();
  shape(c,COAT.m,COAT.o,2.6,()=>c.roundRect(-72,405,144,26,8));
  for(const s of[-1,1]){hand(c,'tips',s*128,470,Math.PI-s*.1,s);limb(c,[[s*104,206],[s*148,330],[s*128,468]],50,52,COAT.l,COAT.o,COAT.m)}
  const hg=hairGrad(c,-150,320);
  shape(c,hg,HAIR.o,3,()=>{c.moveTo(-117,20);c.bezierCurveTo(-132,-82,-84,-148,0,-148);c.bezierCurveTo(84,-148,132,-82,117,20);c.bezierCurveTo(150,100,140,170,132,220);c.lineTo(-132,220);c.bezierCurveTo(-140,170,-150,100,-117,20)});
  [[-105,-146,300],[105,150,292],[-75,-104,326],[75,108,322],[-42,-62,305],[42,60,312],[0,4,334]].forEach(([r,x,y],i)=>hlock(c,hg,2.6,r-34,120,r+34,120,x+Math.sin(t*2+i)*7*p.wind.a+w*48,y-Math.abs(w)*24,i%2?15:-15));
  c.fillStyle=hg;c.beginPath();c.moveTo(-128,80);c.lineTo(128,80);c.lineTo(124,150);c.quadraticCurveTo(0,215,-124,150);c.fill();
  c.globalAlpha=.4;c.strokeStyle=HAIR.d;c.lineWidth=2.4;for(const x of[-100,-66,-34,0,34,66,100]){c.beginPath();c.moveTo(x*.15,-150);c.bezierCurveTo(x*1.1,-100,x*1.15,60,x*1.02+w*12,190);c.stroke()}
  c.globalAlpha=.8;c.fillStyle=HAIR.hi;c.beginPath();for(let i=0;i<=16;i++){const u=i/8-1;c.lineTo(u*106,-72+u*u*32-(i%2?13:4))}for(let i=16;i>=0;i--){const u=i/8-1;c.lineTo(u*106,-72+u*u*32+(i%2?4:12))}c.fill();c.globalAlpha=1;
  const ah=Math.sin(t*3.1)*5+w*10;c.lineCap='round';for(const[q,l]of[[HAIR.o,12],[HAIR.m,7]]){c.strokeStyle=q;c.lineWidth=l;c.beginPath();c.moveTo(3,-144);c.bezierCurveTo(32+ah,-178,-2+ah,-204,-24+ah,-184);c.quadraticCurveTo(-31+ah,-173,-17+ah,-169);c.stroke()}
  c.restore();
}
// 1キャラを別キャンバスに描いてから、色味とリムライトを合成して返す
const _cb=document.createElement('canvas'),_rb=document.createElement('canvas');
function taki(ctx,x,y,s,t,p={}){
  p={...p,wind:{a:1,x:0,...(p.wind||{})}};
  const W=ctx.canvas.width,H=ctx.canvas.height,m=ctx.getTransform();
  for(const b of[_cb,_rb])if(b.width!=W||b.height!=H){b.width=W;b.height=H}
  const c=_cb.getContext('2d');c.setTransform(1,0,0,1,0,0);c.globalCompositeOperation='source-over';c.clearRect(0,0,W,H);
  c.setTransform(m);LW=clamp(1.35/s,.5,1.15);c.translate(x,y);c.rotate(p.rot||0);c.scale(s*(p.sx??1),s);
  if(p.back)drawBack(c,t,p);
  else{const yaw=p.yaw||0;
    c.save();c.rotate((p.tilt||0)*.6);drawBackHair(c,t,p.wind,yaw);c.restore();
    drawBody(c,t,p,yaw);
    c.save();c.translate(0,100);c.rotate(p.tilt||0);c.translate(0,-100+Math.sin(t*1.9-.5)*2);drawHead(c,t,p);c.restore();
    if(p.pose=='reach'||p.pose=='point'||p.pose=='tube'){}
  }
  c.setTransform(1,0,0,1,0,0);
  if(p.tint){const r=_rb.getContext('2d');r.globalCompositeOperation='source-over';r.clearRect(0,0,W,H);r.drawImage(_cb,0,0);
    const g=c.createLinearGradient(0,0,p.tintH?W:0,p.tintH?0:H);p.tint.forEach((q,i)=>g.addColorStop(i/Math.max(1,p.tint.length-1),q));
    c.globalCompositeOperation='multiply';c.fillStyle=g;c.fillRect(0,0,W,H);c.globalCompositeOperation='destination-in';c.drawImage(_rb,0,0)}
  if(p.rim){const r=_rb.getContext('2d'),k=W/1920*(p.rimW||7);r.globalCompositeOperation='source-over';r.clearRect(0,0,W,H);r.drawImage(_cb,0,0);r.globalCompositeOperation='destination-out';r.drawImage(_cb,-k*(p.rimX??1),k*.7);r.globalCompositeOperation='source-in';r.fillStyle=p.rim;r.fillRect(0,0,W,H);
    c.globalCompositeOperation='source-atop';c.globalAlpha=p.rimA??.75;c.drawImage(_rb,0,0);c.globalAlpha=1}
  c.globalCompositeOperation='source-over';
  ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha*=p.alpha??1;
  if(p.glow){ctx.shadowColor=p.glow;ctx.shadowBlur=W/1920*(p.glowW||30)}
  ctx.drawImage(_cb,0,0);ctx.restore();
}
