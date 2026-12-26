// 使い方: node render.cjs <bgm.wav> <出力.mp4> [幅=1920] [並列=4] / node render.cjs --sheet <出力フォルダ> <秒,秒,...> [幅]
const {chromium}=require('playwright'),{spawn,execFileSync}=require('child_process'),fs=require('fs'),path=require('path'),os=require('os');
const FPS=30,N=2700,url='file://'+path.join(__dirname,'index.html');
async function open(w){const b=await chromium.launch({args:['--allow-file-access-from-files']});const p=await b.newPage();p.on('pageerror',e=>{console.error('PAGE',e.message);process.exitCode=1});await p.goto(`${url}?render=1&w=${w}`);if(!await p.evaluate(()=>window.ready))throw Error('フォント読込失敗');return[b,p]}
const grab=(p,t)=>p.evaluate(t=>{renderAt(t);return cv.toDataURL('image/jpeg',.96)},t).then(u=>Buffer.from(u.split(',')[1],'base64'));
(async()=>{const a=process.argv.slice(2);
if(a[0]=='--sheet'){const ts=a[2].split(',').map(Number);fs.mkdirSync(a[1],{recursive:true});await Promise.all([0,1,2,3].map(async k=>{const[b,p]=await open(+(a[3]||480));for(let i=k;i<ts.length;i+=4)fs.writeFileSync(path.join(a[1],String(i).padStart(3,'0')+'.jpg'),await grab(p,ts[i]));await b.close()}));return}
const[wav,out,w=1920,J=4]=a,d=fs.mkdtempSync(path.join(os.tmpdir(),'op-')),C=[...Array(N/30).keys()],segs=C.map(i=>path.join(d,`${String(i).padStart(3,'0')}.mp4`));let done=0;
await Promise.all([...Array(+J)].map(async()=>{const[b,p]=await open(+w);while(C.length){const s=C.shift();
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r',FPS,'-i','-','-vf','scale=out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18','-threads','1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-bf','2','-video_track_timescale','30000',segs[s]],{stdio:['pipe','inherit','inherit']});
  const fin=new Promise((r,j)=>ff.on('close',c=>c?j(Error('ffmpeg '+c)):r()));for(let f=0;f<30;f++){const x=await grab(p,s+f/FPS);if(!ff.stdin.write(x))await new Promise(r=>ff.stdin.once('drain',r))}ff.stdin.end();await fin;if(++done%10==0)console.log(done+'/90秒')}await b.close()}));
fs.writeFileSync(path.join(d,'l.txt'),segs.map(s=>`file '${s}'`).join('\n'));
execFileSync('ffmpeg',['-v','error','-y','-f','concat','-safe','0','-i',path.join(d,'l.txt'),'-i',wav,'-c:v','copy','-c:a','aac','-b:a','256k','-t','90','-movflags','+faststart',out],{stdio:'inherit'});fs.rmSync(d,{recursive:true})})().catch(e=>{console.error(e);process.exit(1)});
