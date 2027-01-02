import test from "node:test";
import assert from "node:assert/strict";
import app from "../worker/index.js";
const market={key:"paper-test",secret:"paper-secret"};
const post=async(data)=>{const r=await app.fetch(new Request("https://example.test/api/news",{method:"POST",headers:{"content-type":"application/json",origin:"https://example.test"},body:JSON.stringify(data)}),{}); return {status:r.status,data:await r.json()}};
const article=(id,symbol,headline,source="News A",extra={})=>({id,symbols:[symbol],headline,summary:"",source,url:"https://example.com/"+id,created_at:new Date(Date.now()-600000).toISOString(),...extra});
test("news endpoint validates symbols and requires market credentials",async()=>{
 assert.equal((await post({symbols:[]})).status,400);
 assert.equal((await post({symbols:["TSLA"]})).status,400);
});
test("each ticker gets its own news; mixed, stale and unsupported news cannot generate directional signals",async()=>{
 const original=globalThis.fetch; const calls=[];
 const articles={TSLA:[article(1,"TSLA","Tesla beats estimates"),article(2,"TSLA","Tesla beats estimates"),article(3,"TSLA","Tesla cuts guidance","News B",{created_at:"2000-01-01T00:00:00Z"}),article(4,"MSFT","Microsoft cuts outlook")],AAPL:[article(5,"AAPL","Apple cuts guidance","News A",{url:"javascript:alert(1)"})],MSFT:[article(6,"MSFT","Microsoft beats estimates"),article(7,"MSFT","Microsoft cuts guidance")],SPY:[],ANT:[article(8,"ANT","Anthropic may raise guidance")]};
 globalThis.fetch=async(url,opts)=>{const u=new URL(url);assert.equal(u.hostname,"data.alpaca.markets");assert.equal(opts.headers["APCA-API-KEY-ID"],market.key);const sym=u.searchParams.get("symbols");calls.push(sym);if(sym==="RIVN")return Response.json({message:"Feed unavailable"},{status:503});return Response.json({news:articles[sym]||[]});};
 try{
  const symbols=["TSLA","AAPL","MSFT","SPY","ANT","RIVN"];const r=await post({symbols,market});assert.equal(r.status,200);
  const rows=Object.fromEntries(r.data.rows.map(x=>[x.symbol,x]));assert.equal(rows.TSLA.signal,4);assert.equal(rows.TSLA.articles.length,1);assert.equal(rows.AAPL.signal,3);assert.equal(rows.AAPL.articles[0].url,"");assert.equal(rows.MSFT.signal,1);assert.equal(rows.SPY.signal,1);assert.equal(rows.ANT.signal,1);assert.ok(rows.RIVN.error);assert.equal(r.data.errors,1);assert.deepEqual(calls.sort(),symbols.slice().sort());
  const r2=await post({symbols:["TSLA"],market,known:{TSLA:rows.TSLA.fingerprint}});assert.equal(r2.data.rows[0].unchanged,true);assert.ok(!JSON.stringify(r).includes(market.secret));
 }finally{globalThis.fetch=original;}
});
test("AI ratings require valid evidence and two source names for strongest levels; unchanged news skips AI",async()=>{
 const original=globalThis.fetch;let aiCalls=0;const syms=["TSLA","AAPL","MSFT","RIVN"];
 const data=Object.fromEntries(syms.map(s=>[s,[article(s+"1",s,s+" headline one","News A"),article(s+"2",s,s+" headline two",s==="MSFT"?"News A":"News B")]]));
 globalThis.fetch=async(url,opts)=>{
  if(String(url).includes("api.openai.com")){aiCalls++;const body=JSON.parse(opts.body);assert.equal(body.store,false);const rows=syms.map(s=>({symbol:s,sentiment:s==="AAPL"?"strong_negative":"strong_positive",confidence:"high",reason:"Test fixture",evidence_ids:s==="RIVN"?["unrelated"]:[s+"1",s+"2"]}));return Response.json({output:[{type:"message",content:[{type:"output_text",text:JSON.stringify({results:rows})}]}]});}
  return Response.json({news:data[new URL(url).searchParams.get("symbols")]});
 };
 try{
  const p={symbols:syms,market,mode:"ai",aiKey:"fake-ai-key"};const r=await post(p);assert.equal(r.status,200);assert.deepEqual(r.data.rows.map(x=>x.signal),[5,2,4,1]);assert.equal(aiCalls,1);
  const known=Object.fromEntries(r.data.rows.map(x=>[x.symbol,x.fingerprint]));const r2=await post({...p,known});assert.ok(r2.data.rows.every(x=>x.unchanged));assert.equal(aiCalls,1);
 }finally{globalThis.fetch=original;}
});
test("AI failure produces clearly flagged heuristic fallback",async()=>{
 const original=globalThis.fetch;
 globalThis.fetch=async(url)=>String(url).includes("api.openai.com")?Response.json({message:"AI down"},{status:503}):Response.json({news:[article("x","TSLA","Tesla beats expectations")]});
 try{const r=await post({symbols:["TSLA"],market,mode:"ai",aiKey:"fake-ai-key"});assert.equal(r.data.rows[0].signal,4);assert.equal(r.data.rows[0].fallback,true);assert.equal(r.data.rows[0].retry_ai,true);assert.ok(r.data.ai_error);}finally{globalThis.fetch=original;}
});
