const fs=require('node:fs'), path=require('node:path');
const runtime=path.join(process.env.LOCALAPPDATA,'ScrollCraft','runtime');
function builtinCurves() {
  const bound = v=>Math.min(1,Math.max(0,v));
  const Easing={bezier:()=>t=>t*t*(3-2*t),in:f=>f,quad:t=>t*t,inOut:()=>t=>(1-Math.cos(Math.PI*t))/2,sin:t=>1-Math.cos(t*Math.PI/2)};
  const spring=({frame,durationInFrames})=>1-Math.pow(1-bound(frame/durationInFrames),4);
  const interpolate=(x,[a,b],[lo,hi],opts)=>lo+(hi-lo)*opts.easing(bound((x-a)/(b-a)));
  return {spring,interpolate,Easing};
}
const {spring,interpolate,Easing}=process.env.WEBSITE_STORY_FREE_CURVES==='1'?builtinCurves():require('node:module').createRequire(path.join(runtime,'package.json'))('remotion');

const dir=process.argv[2];
const data=JSON.parse(fs.readFileSync(path.join(dir,'timing.json'),'utf8'));
const {fps,shots}=data;
const curve=Easing.bezier(.32,0,.14,1);
const step=(x,a,b,easing=curve)=>interpolate(x,[a,b],[0,1],{easing,extrapolateLeft:'clamp',extrapolateRight:'clamp'});
const layout=s=>s?.layout==='split'?1:0;
const frames=[];
for(let i=0;i<shots.length;i++){
  const s=shots[i],dur=s.end-s.start, ev=s.hit-s.start;
  const [x,y,z]=s.frame||[.5,.5,1.1];
  for(let f=0;f<dur;f++){
    const t=f/dur;
    const intro=spring({fps,frame:f,config:{mass:1,damping:25,stiffness:132},durationInFrames:Math.min(64,dur*.5)});
    const out=step(f,dur-26,dur,Easing.in(Easing.quad));
    const title=(i===shots.length-1?1:1-out)*intro;
    const split=layout(s);
    const wide=split+(layout(shots[i-1]||s)-split)*(1-step(f,0,66));
    const pos=Math.max(0,Math.min(1,(ev+(s.glide||0)*fps*.92)/dur));
    const after=(s.click||s.hover)&&z>1.22; const focus=after?step(t,Math.min(.57,pos+.025),Math.min(.84,pos+.30),Easing.inOut(Easing.sin)):step(t,Math.max(0,Math.min(.56,pos-.24)),Math.min(.82,pos*.55+.33),Easing.inOut(Easing.sin));
    const release=i===shots.length-1?0:step(t,.73,1,Easing.inOut(Easing.sin));
    const zoom=1+(.009*Math.sin(t*Math.PI)+(z-1)*focus)*(1-release);
    const fade=s.url?step(f,0,19):1;
    const opacity=fade*(shots[i+1]?.url?1-step(f,dur-20,dur):1);
    frames.push([wide,zoom,Math.min(1,Math.max(0,x)),Math.min(1,Math.max(0,y)),intro,title,opacity]);
  }
}
fs.writeFileSync(path.join(dir,'motion.json'),JSON.stringify(frames));
