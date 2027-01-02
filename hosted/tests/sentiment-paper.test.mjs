import test from "node:test";
import assert from "node:assert/strict";
import app from "../worker/index.js";
const market={key:"fake-paper",secret:"fake-secret"};
const req=async(path,body,env={},user="owner")=>{let r=await app.fetch(new Request("https://test.example"+path,{method:"POST",headers:{"content-type":"application/json","origin":"https://test.example","oai-authenticated-user-id":user},body:JSON.stringify(body)}),env);return await r.json()};
const signal=(n,f="a",extra={})=>({symbol:"TSLA",signal:n,fingerprint:f,checked_at:new Date().toISOString(),method:"ai",confidence:"High",...extra});
test("paper trader maps all five signals, uses bid/ask, prevents repeat fills and never calls order endpoints",async()=>{
 const old=globalThis.fetch;let open=true,stale=false;
 globalThis.fetch=async url=>{const u=new URL(url);if(u.pathname==="/v2/clock")return Response.json({is_open:open});assert.equal(u.pathname,"/v2/stocks/quotes/latest");return Response.json({quotes:{TSLA:{bp:99,ap:100,t:new Date(Date.now()-(stale?300000:0)).toISOString()}}});};
 try{
  const p={initial:10000,buyDollars:250,maxExposure:10,market};const run=(rows,state)=>req("/api/sentiment-paper",{...p,rows,state});
  let r=await run([signal(5)],null);assert.equal(r.state.positions.TSLA.qty,5);assert.equal(r.state.cash,9500);
  r=await run([signal(5)],r.state);assert.equal(r.state.fills.length,1);
  r=await run([signal(4,"b")],r.state);assert.equal(r.state.positions.TSLA.qty,7);
  r=await run([signal(3,"c")],r.state);assert.equal(r.state.positions.TSLA.qty,4);assert.equal(r.state.fills.at(-1).price,99);
  r=await run([signal(1,"d")],r.state);assert.equal(r.state.positions.TSLA.qty,4);
  stale=true;r=await run([signal(2,"e")],r.state);assert.equal(r.state.positions.TSLA.qty,4);
  stale=false;open=false;r=await run([signal(2,"e")],r.state);assert.equal(r.state.positions.TSLA.qty,4);
  open=true;r=await run([signal(2,"e")],r.state);assert.equal(r.state.positions.TSLA,undefined);assert.equal(r.state.cash,9993);
  r=await run([signal(4,"f",{method:"local",confidence:"Low"})],r.state);assert.equal(r.state.positions.TSLA,undefined);
 }finally{globalThis.fetch=old;}
});
test("MCP private snapshot reads only caller's news and marks stale assessments unknown",async()=>{
 const map=new Map(),env={BUCKET:{get:async k=>map.has(k)?{json:async()=>JSON.parse(map.get(k))}:null,put:async(k,v)=>map.set(k,v)}};
 const old=globalThis.fetch;globalThis.fetch=async()=>Response.json({news:[{id:1,symbols:["TSLA"],headline:"Tesla beats expectations",source:"News A",created_at:new Date().toISOString(),url:"https://example.test/article"}]});
 try{
  let r=await req("/api/news",{symbols:["TSLA"],market},env);assert.equal(r.shared,true);
  const rpc=(method,params,user="owner")=>req("/mcp",{jsonrpc:"2.0",id:1,method,params},env,user);
  let list=await rpc("tools/list");assert.equal(list.result.tools.length,2);
  const call={name:"get_sentiment_signals",arguments:{symbols:["TSLA"]}};
  let report=await rpc("tools/call",call);let data=JSON.parse(report.result.content[0].text);assert.equal(data.rows[0].signal,4);assert.equal(data.stale,false);
  assert.equal((await rpc("tools/call",call,"another")).result.isError,true);
  const stored=JSON.parse(map.get("signals/owner.json"));stored.checked_at="2000-01-01T00:00:00Z";map.set("signals/owner.json",JSON.stringify(stored));
  report=await rpc("tools/call",call);data=JSON.parse(report.result.content[0].text);assert.equal(data.rows[0].signal,1);assert.equal(data.stale,true);
 }finally{globalThis.fetch=old;}
});
