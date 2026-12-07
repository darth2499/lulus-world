// Fetch fairness check. Runs the game's own flight maths (the blocks between "// SIM>>" and "// <<SIM" in poodle-fetch.html)
// and answers two questions for every room and every point of the streak ramp:
//   1. Is every round it can generate solvable, with room to spare? (a perfect throw exists, and how wide is the margin)
//   2. How often does a simulated human (noisy power and aim) catch, and how long do their streaks run?
// Run from the repo root:  /System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc tools/fetch-fair.js
// (or any JS shell that has print() and read(); with node: define print=console.log and read=fs.readFileSync(p,'utf8'))
const src=read('poodle-fetch.html'), blocks=[]; let at=0;
for(;;){ const a=src.indexOf('// SIM>>',at); if(a<0) break; const b=src.indexOf('// <<SIM',a); blocks.push(src.slice(a,b)); at=b+8; }
const lib=new Function('clamp','lerp',blocks.join('\n')+'\nreturn {G,THETA,START,LEVELS,CATCH_R,WIND_K,SLOPE_MAX,CAM_H,ARR_Y,launchSpeed,diffOf,assistOf,fpFor,planThrow,slopeNeed,swayOf,pull};')(
  (v,a,b)=>Math.max(a,Math.min(b,v)),(a,b,u)=>a+(b-a)*u);
const {START,LEVELS,THETA,WIND_K,SLOPE_MAX,launchSpeed,diffOf,assistOf,fpFor,planThrow,slopeNeed,swayOf}=lib;

let seed=12345; const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
const gauss=()=>Math.sqrt(-2*Math.log(rnd()+1e-12))*Math.cos(2*Math.PI*rnd());
const idealT=plane=>(plane-START.z)/(launchSpeed(plane)*Math.cos(THETA));
const PW=390, PH=844, F=Math.min(PH*0.95,PW*1.6); // phone portrait: how far sideways the screen shows at a depth
const visX=z=>Math.max(0,(PW/2-Math.max(56,PW*0.12))*z/F-0.15);

// ---- a round exactly as the game builds it (orig=true: the game before the ramp: full wind from the start, no help, no sway)
function round(L,streak,orig){
  const sw=orig?null:swayOf(L,streak), A=sw?sw.A:0;
  const hz=L.zr[0]+rnd()*(L.zr[1]-L.zr[0]), plane=hz-0.06;
  const cx=(rnd()*2-1)*Math.max(0,Math.min(L.xr,visX(hz))-A);
  const cap=orig?L.wind:L.wind*(0.4+0.6*Math.min(1,streak/12));
  let wind=0;
  for(let k=0;k<12;k++){ wind=Math.round((rnd()*2-1)*cap*100)/100; if(orig||Math.abs(slopeNeed(plane,cx,wind*WIND_K))<=SLOPE_MAX) break; }
  if(!orig&&Math.abs(slopeNeed(plane,cx,wind*WIND_K))>SLOPE_MAX) wind=0;
  const hx=cx+(sw?sw.A*Math.sin(rnd()*6.283):0);
  const as=orig?{kr:0,kx:0}:assistOf(diffOf(streak),L);
  return {hz,plane,hx,windA:wind*WIND_K,wind,kr:as.kr,kx:as.kx,swayA:A,swayW:sw?Math.PI*2/sw.per:0};
}
const PROF={casual:{sp:0.13,sa:0.14,sw:0.25},average:{sp:0.09,sa:0.09,sw:0.15},skilled:{sp:0.06,sa:0.05,sw:0.08}};
function human(L,r,p){
  const fp=fpFor(L,r.plane)*(1+gauss()*p.sp), T=idealT(r.plane), drift=0.5*r.windA*T*T;
  const xw=r.hx-drift*(1+gauss()*p.sw)+gauss()*p.sa+gauss()*0.5*r.swayA*r.swayW*0.12;
  return planThrow(L,fp,xw,r).pl.kind==='catch';
}

// ---- 1. solvability and margins over the whole generator range
print('== 1. perfect-throw solvability and margins (every spot x wind the game can generate) ==');
for(const L of LEVELS){
  for(const streak of [0,6,12,24,40]){
    const cap=L.wind*(0.4+0.6*Math.min(1,streak/12)), sw=swayOf(L,streak), A=sw?sw.A:0;
    let n=0,bad=0,minFp=99,minX=99,sumFp=0,sumX=0,maxSlope=0;
    for(let hz=L.zr[0];hz<=L.zr[1]+1e-9;hz+=0.1) for(let hx=-(Math.min(L.xr,visX(hz))); hx<=Math.min(L.xr,visX(hz))+1e-9; hx+=0.2) for(let w=-cap;w<=cap+1e-9;w+=cap/6){
      const plane=hz-0.06, windA=w*WIND_K, slope=slopeNeed(plane,hx,windA); if(Math.abs(slope)>SLOPE_MAX) continue;
      n++; maxSlope=Math.max(maxSlope,Math.abs(slope));
      const as=assistOf(diffOf(streak),L), T=idealT(plane), xw=hx-0.5*windA*T*T, fpi=fpFor(L,plane), o={plane,hx,windA,kr:as.kr,kx:as.kx};
      if(planThrow(L,fpi,xw,o).pl.kind!=='catch'){ bad++; continue; }
      let lo=fpi,hi=fpi; while(planThrow(L,lo-0.005,xw,o).pl.kind==='catch') lo-=0.005; while(planThrow(L,hi+0.005,xw,o).pl.kind==='catch') hi+=0.005;
      let xl=xw,xh=xw; while(planThrow(L,fpi,xl-0.01,o).pl.kind==='catch') xl-=0.01; while(planThrow(L,fpi,xh+0.01,o).pl.kind==='catch') xh+=0.01;
      const fpw=(hi-lo)/fpi*100/2, xwid=(xh-xl)/2; minFp=Math.min(minFp,fpw); minX=Math.min(minX,xwid); sumFp+=fpw; sumX+=xwid;
    }
    print(L.id.padEnd(6),'streak',String(streak).padStart(2),'rounds',n,'unsolvable',bad,'| power window +-%: min',minFp.toFixed(1),'mean',(sumFp/n).toFixed(1),'| aim window +-m: min',minX.toFixed(2),'mean',(sumX/n).toFixed(2),'| max swipe slope',maxSlope.toFixed(2));
  }
}
{ // the original window for comparison
  for(const L of LEVELS){ let n=0,sf=0,sx=0,mf=99,mx=99;
    for(let hz=L.zr[0];hz<=L.zr[1]+1e-9;hz+=0.1){ const plane=hz-0.06,fpi=fpFor(L,plane),o={plane,hx:0,windA:0,kr:0,kx:0}; let lo=fpi,hi=fpi; while(planThrow(L,lo-0.005,0,o).pl.kind==='catch') lo-=0.005; while(planThrow(L,hi+0.005,0,o).pl.kind==='catch') hi+=0.005;
      let xl=0,xh=0; while(planThrow(L,fpi,xl-0.01,o).pl.kind==='catch') xl-=0.01; while(planThrow(L,fpi,xh+0.01,o).pl.kind==='catch') xh+=0.01;
      const a=(hi-lo)/fpi*100/2, b=(xh-xl)/2; n++; sf+=a; sx+=b; mf=Math.min(mf,a); mx=Math.min(mx,b); }
    print('ORIGINAL',L.id.padEnd(6),'power window +-%: min',mf.toFixed(1),'mean',(sf/n).toFixed(1),'| aim window +-m: min',mx.toFixed(2),'mean',(sx/n).toFixed(2)); }
}

// ---- 2. simulated players
print('\n== 2. catch rate of simulated players (20000 throws per cell) ==');
const N=20000;
for(const pn of Object.keys(PROF)){
  for(const L of LEVELS){
    let line=(pn.padEnd(8)+L.id.padEnd(7));
    let o=0; for(let i=0;i<N;i++) if(human(L,round(L,0,true),PROF[pn])) o++;
    line+='ORIGINAL '+(o/N*100).toFixed(0).padStart(3)+'% | new by streak:';
    for(const s of [0,4,8,12,16,20,24,32,40]){ let c=0; for(let i=0;i<N;i++) if(human(L,round(L,s,false),PROF[pn])) c++; line+='  '+s+':'+(c/N*100).toFixed(0)+'%'; }
    print(line);
  }
}
print('\n== 3. streak length of simulated players (4000 runs each, capped at 60) ==');
const runs=(L,p,orig)=>{ const out=[]; for(let i=0;i<4000;i++){ let s=0; while(s<60&&human(L,round(L,s,orig),p)) s++; out.push(s); } out.sort((a,b)=>a-b);
  const mean=out.reduce((a,b)=>a+b,0)/out.length; return 'mean '+mean.toFixed(1)+' median '+out[2000]+' P(>=5) '+(out.filter(x=>x>=5).length/40).toFixed(0)+'% P(>=10) '+(out.filter(x=>x>=10).length/40).toFixed(0)+'% P(>=25) '+(out.filter(x=>x>=25).length/40).toFixed(0)+'%'; };
for(const pn of Object.keys(PROF)) for(const L of LEVELS) print(pn.padEnd(8)+L.id.padEnd(7)+'ORIGINAL '+runs(L,PROF[pn],true)+'\n'+' '.repeat(15)+'NEW      '+runs(L,PROF[pn],false));
