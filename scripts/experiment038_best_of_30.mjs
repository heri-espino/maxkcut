// Experiment038: deterministic best-of-30 plots; Node.js, no dependencies.
import fs from "node:fs";
import path from "node:path";
function build(s){
 const methods=["gw","random-sweep","kmeansnm"],names=["Repeated GW","Random sweep","KMeansNM"],colors=["#4477AA","#228833","#AA3377"];
 const rows=new Map(),seen=new Set(),counts=new Map();
 for(const line of s.trim().split(/\r?\n/).slice(1)){
  const [graph,start,method,p,stop,last,reason,quality,cut]=line.split(",");
  if(p!=="300")continue;
  const k=graph+"|"+method,key=k+"|"+start, q=+quality,c=+cut, st=+start;
  if(seen.has(key)||!methods.includes(method)||!Number.isFinite(q)||!Number.isFinite(c)||!Number.isInteger(st)||st<1||st>30)throw Error("Invalid policy row: "+key);
  seen.add(key);counts.set(k,(counts.get(k)||0)+1);
  const prev=rows.get(k);if(!prev||c>prev.cut||(c===prev.cut&&st<prev.start))rows.set(k,{graph,method,start:st,quality:q,cut:c});
 }
 const graphs=[...new Set([...rows.values()].map(x=>x.graph))].sort((a,b)=>+a.slice(1)-+b.slice(1));
 if(graphs.length!==71||rows.size!==213||seen.size!==6390||[...counts.values()].some(n=>n!==30))throw Error("Incomplete graph/start coverage");
 const csv="graph,method,patience,best_start,best_cut,best_quality_percent,shortfall_pp\n"+graphs.flatMap(g=>methods.map(m=>{const x=rows.get(g+"|"+m);return [g,m,300,x.start,x.cut,x.quality,100-x.quality].join(",")})).join("\n")+"\n";
 function svg(gap){
  const W=1200,H=830,left=76,right=30,top=120,panelH=218,plotH=165;
  const values=[...rows.values()].map(x=>gap?100-x.quality:x.quality);
  const lo=gap?Math.min(0,Math.floor(Math.min(...values)/2)*2):0,hi=gap?Math.max(2,Math.ceil(Math.max(...values)/2)*2):Math.max(110,Math.ceil(Math.max(...values)/10)*10);
  const ticks=gap?Array.from({length:Math.round((hi-lo)/2)+1},(_,i)=>lo+i*2):[0,20,40,60,80,100];
  const esc=x=>String(x).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
  let v=[`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${gap?"Shortfall from best-known reference":"Best of 30 cuts per graph"}">`,`<rect width="${W}" height="${H}" fill="white"/>`,`<g font-family="STIX Two Text, STIXGeneral, Georgia, serif" fill="#202124">`,`<text x="${W/2}" y="31" text-anchor="middle" font-size="25" font-weight="bold">${gap?"Best-of-30 cut: shortfall from the reference":"Best solutions for each G-set graph"}</text>`,`<text x="${W/2}" y="56" text-anchor="middle" font-size="15">Experiment038 · patience 300 · 71 graphs · 30 matched initializations</text>`];
  for(let j=0;j<3;j++){const x=350+j*185;v.push(`<rect x="${x}" y="72" width="17" height="13" fill="${colors[j]}"/><text x="${x+24}" y="83" font-size="15">${names[j]}</text>`);}
  v.push(`<text x="${W/2}" y="104" text-anchor="middle" font-size="13" fill="#505050">${gap?"Percentage points below archived reference (smaller is better; zero = match)":"100 × best signed cut / archived best-known cut (higher is better)"}</text>`);
  for(let i=0;i<3;i++){
   const gs=graphs.slice(24*i,24*i+24),y0=top+i*panelH,y=x=>y0+plotH*(hi-x)/(hi-lo),step=(W-left-right)/gs.length,bw=step*.23;
   for(const tick of ticks){v.push(`<line x1="${left}" y1="${y(tick)}" x2="${W-right}" y2="${y(tick)}" stroke="#dedede" stroke-width="1"/>`,`<text x="${left-8}" y="${y(tick)+4}" text-anchor="end" font-size="13">${tick}${gap?"":"%"}</text>`);}
   const ref=gap?0:100;v.push(`<line x1="${left}" y1="${y(ref)}" x2="${W-right}" y2="${y(ref)}" stroke="#404040" stroke-width="1.2" stroke-dasharray="5 4"/>`);
   gs.forEach((g,j)=>{const x=left+(j+.5)*step;methods.forEach((m,k)=>{const z=rows.get(g+"|"+m),val=gap?100-z.quality:z.quality,y1=y(val),y2=y(0);v.push(`<rect x="${(x+(k-1)*bw-bw/2).toFixed(2)}" y="${Math.min(y1,y2).toFixed(2)}" width="${(bw*.92).toFixed(2)}" height="${Math.abs(y2-y1).toFixed(2)}" fill="${colors[k]}"><title>${esc(g)} — ${names[k]}: cut ${z.cut}, ${z.quality.toFixed(5)}%, start ${z.start}</title></rect>`);});v.push(`<text x="${x.toFixed(2)}" y="${y0+plotH+17}" font-size="12" text-anchor="middle">${esc(g)}</text>`);});
  }
  v.push(`<text x="${W/2}" y="${H-12}" font-size="13" text-anchor="middle" fill="#505050">Reference is best known, not necessarily a proven optimum. Best-of-30 is not an average.</text>`,`</g></svg>`);
  return v.join("\n")+"\n";
 }
 return {csv,absolute:svg(false),gap:svg(true)};
}
const root=process.argv[2]||"results/gset/experiment038-patience300/full";
const out=build(fs.readFileSync(path.join(root,"data/per_start_policy.csv"),"utf8"));
fs.mkdirSync(path.join(root,"figures"),{recursive:true});
fs.writeFileSync(path.join(root,"data/best_of_30.csv"),out.csv);
fs.writeFileSync(path.join(root,"figures/best_of_30.svg"),out.absolute);
fs.writeFileSync(path.join(root,"figures/best_of_30_shortfall.svg"),out.gap);
