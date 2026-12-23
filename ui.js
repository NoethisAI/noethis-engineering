"use strict";
const by=id=>document.getElementById(id);
const assetFor=scope=>scope==="north"?"N-101":"S-201";
let revision=0, healthRevision=0, checkRevision=0, reads=null, checks=null;
function node(tag, text){const n=document.createElement(tag);n.textContent=String(text);return n}
function state(id,message,status=""){const e=by(id);e.textContent=message;e.dataset.state=status}
function validReadings(data,scope){
 const asset=assetFor(scope);
 return data?.fictional===true&&Array.isArray(data.readings)&&data.readings.every(r=>r.asset===asset&&r.unit==="degC"&&typeof r.observed_at==="string"&&Number.isFinite(r.value));
}
function agrees(rows,s){
 if(s?.fictional!==true||s.unit!=="degC"||s.count!==rows.length)return false;
 if(!rows.length)return s.mean===null&&s.min===null&&s.max===null;
 const values=rows.map(r=>r.value),mean=values.reduce((a,b)=>a+b,0)/values.length;
 return Number.isFinite(s.mean)&&Math.abs(s.mean-mean)<=.00050001&&s.min===values.reduce((a,b)=>Math.min(a,b),Infinity)&&s.max===values.reduce((a,b)=>Math.max(a,b),-Infinity);
}
async function health(){
 const ticket=++healthRevision;by("health").textContent="Checking…";
 try{
  const r=await fetch("/health",{cache:"no-store",signal:AbortSignal.timeout(4000)});
  const x=await r.json();if(ticket!==healthRevision)return;
  by("health").textContent=r.ok&&x.fictional===true&&x.status==="example service"?"Responding":"Unexpected response";
 }catch{if(ticket===healthRevision)by("health").textContent="Unavailable"}
}
function resetChecks(){
 checks?.abort();checkRevision++;by("run-checks").disabled=false;
 const row=node("tr","");const cell=node("td","Select an asset and run the checks.");cell.colSpan=4;row.append(cell);by("check-rows").replaceChildren(row);state("check-status","Not run");
}
async function load(){
 const ticket=++revision;reads?.abort();reads=new AbortController();const controller=reads,signal=controller.signal;const timer=setTimeout(()=>controller.abort(),5000);
 resetChecks();
 const scope=by("asset").value, asset=assetFor(scope);
 state("status","Loading fictional rows…");by("rows").replaceChildren();by("summary").replaceChildren();by("load").disabled=true;
 try{
  const headers={"X-Example-Scope":scope};
  const [a,b]=await Promise.all([fetch("/api/readings?asset="+asset,{headers,signal}),fetch("/api/summary?asset="+asset,{headers,signal})]);
  if(!a.ok||!b.ok)throw Error("request failed");
  const [data,s]=await Promise.all([a.json(),b.json()]);
  if(ticket!==revision)return;
  if(!validReadings(data,scope)||!agrees(data.readings,s)){
   state("status","Inconsistent or unexpected response. Refresh the example.","error");return;
  }
  by("rows").replaceChildren(...data.readings.map(r=>{const tr=node("tr","");tr.append(node("td",r.asset),node("td",r.observed_at),node("td",r.value+" °C"));return tr}));
  by("summary").replaceChildren(...[["Count",s.count],["Mean",s.mean===null?"Unavailable":s.mean+" °C"],["Range",s.min===null?"Unavailable":s.min+"–"+s.max+" °C"]].map(([label,value])=>{const div=node("div",label);div.className="tile";div.append(node("b",value));return div}));
  state("status","Loaded fictional measurements for "+asset+".","success");
 }catch{if(ticket===revision)state("status","Example unavailable. Check the local server.","error")}
 finally{clearTimeout(timer);if(ticket===revision)by("load").disabled=false}
}
async function runChecks(){
 resetChecks();const ticket=checkRevision;checks=new AbortController();const controller=checks,signal=controller.signal;const timer=setTimeout(()=>controller.abort(),5000);
 const scope=by("asset").value,asset=assetFor(scope),other=assetFor(scope==="north"?"south":"north");
 const specs=[["Selected asset","/api/readings?asset="+asset,200],["Mismatched example scope","/api/readings?asset="+other,403],["Missing asset query","/api/readings",400]];
 by("run-checks").disabled=true;state("check-status","Running read-only requests…");
 const results=await Promise.all(specs.map(async ([label,path,expected])=>{
  try{
   const r=await fetch(path,{headers:{"X-Example-Scope":scope},signal,cache:"no-store"});
   const x=await r.json();
   const shape=expected===200?validReadings(x,scope):typeof x?.error==="string";
   return {label,expected,observed:r.status,pass:r.status===expected&&shape};
  }catch{return {label,expected,observed:"Unavailable",pass:false}}
 }));
 clearTimeout(timer);if(ticket!==checkRevision)return;
 by("check-rows").replaceChildren(...results.map(r=>{
  const tr=node("tr",""),verdict=node("td",r.pass?"Matched":"Not matched");verdict.className=r.pass?"pass":"fail";
  tr.append(node("td",r.label),node("td",r.expected),node("td",r.observed),verdict);return tr;
 }));
 const passed=results.filter(r=>r.pass).length;state("check-status",passed+" of "+results.length+" expected responses matched.",passed===results.length?"success":"error");
 by("run-checks").disabled=false;
}
by("load").addEventListener("click",load);by("asset").addEventListener("change",load);
by("health-check").addEventListener("click",health);by("run-checks").addEventListener("click",runChecks);
health();load();
