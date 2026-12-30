import test from "node:test";
import assert from "node:assert/strict";
import app from "../worker/index.js";

const get = path => app.fetch(new Request("https://example.test"+path), {});
async function post(path, data, env = {}) {
  const response = await app.fetch(new Request("https://example.test"+path, {
    method:"POST", headers:{"content-type":"application/json","origin":"https://example.test"},
    body:JSON.stringify(data)
  }), env);
  return {status:response.status, data:await response.json()};
}
test("dashboard and script serve; real data selected by default", async () => {
  const html = await (await get("/")).text();
  assert.match(html, /Strategy chat/);
  assert.match(html, /value="alpaca" selected/);
  const js = await (await get("/app.js")).text();
  new Function(js); // Parse browser script without executing it.
});
test("hosted demo matches Python reference", async () => {
  const {status,data} = await post("/api/backtest",{source:"demo"});
  assert.equal(status,200);
  assert.equal(data.summary.paper_fills,4);
  assert.ok(Math.abs(data.summary.final_equity-9950.5728865456315)<.01);
});
test("custom strategy creation, revision and validation", async () => {
  let {data} = await post("/api/strategy",{message:"Buy when RSI(14) is below 30. Sell when RSI(14) is above 70."});
  assert.equal(data.draft.entry.conditions[0].left.kind,"rsi");
  assert.equal(data.draft.exit.conditions[0].right.value,70);
  const revision = await post("/api/strategy",{message:"Change buy threshold to 25",current:data.draft});
  assert.equal(revision.data.draft.entry.conditions[0].right.value,25);
  const invalid = await post("/api/strategy/validate",{draft:{name:"bad"}});
  assert.equal(invalid.status,400);
});
test("custom crossover uses subsequent open and preserves existing risk gate", async () => {
  const {data} = await post("/api/strategy",{message:"Buy when SMA(3) crosses above SMA(6). Sell when SMA(3) crosses below SMA(6)."});
  const run = await post("/api/backtest",{source:"demo",strategy:"custom",rules:data.draft});
  assert.equal(run.status,200);
  assert.ok(run.data.fills.length>0);
  assert.ok(run.data.fills.every(f=>f.timestamp>f.proposal_timestamp));
  assert.ok(run.data.custom_rules.entry.conditions[0].op==="cross_above");
});
test("multiple conditions and position-return exit", async () => {
  const {data} = await post("/api/strategy",{message:"Buy when ROC(5) is above 3. Sell when position return is above 8 or position return is below -5."});
  assert.equal(data.draft.exit.logic,"any");
  assert.equal(data.draft.exit.conditions[0].left.kind,"return_pct");
  assert.equal((await post("/api/backtest",{source:"demo",strategy:"custom",rules:data.draft})).status,200);
});
test("unsupported strategy does not silently generate rules", async () => {
  const {data} = await post("/api/strategy",{message:"Buy when breaking news is positive; use options"});
  assert.equal(data.draft,null);
});
test("CSV historical import works; missing Alpaca keys fail visibly", async () => {
  const imported = await post("/api/backtest",{source:"csv",symbol:"TEST",csv:"Date,Open,Close\n2024-01-02,10,11\n2024-01-03,12,13"});
  assert.equal(imported.status,200);
  assert.equal(imported.data.price.length,2);
  assert.equal((await post("/api/backtest",{source:"alpaca",symbol:"NVDA",start:"2024-01-01",end:"2024-01-30"})).status,400);
});
test("market connection, stock catalog, historical prices and AI generation with mocked providers", async () => {
  const original=globalThis.fetch;
  const market={key:"fake-paper-key",secret:"fake-paper-secret"};
  globalThis.fetch=async (url,opts) => {
    if(String(url).includes("api.openai.com")){
      assert.equal(JSON.parse(opts.body).store,false);
      return Response.json({output:[{type:"message",content:[{type:"output_text",text:JSON.stringify({draft:{name:"Example",entry:{logic:"all",conditions:[{left:{kind:"close"},op:"gt",right:{kind:"sma",period:3}}]},exit:{logic:"all",conditions:[{left:{kind:"return_pct"},op:"lt",right:{kind:"number",value:-5}}]}},message:"Draft"})}]}]});
    }
    assert.equal(opts.headers["APCA-API-KEY-ID"],market.key);
    assert.equal(opts.headers["APCA-API-SECRET-KEY"],market.secret);
    if(String(url).includes("/assets/AAPL"))return Response.json({symbol:"AAPL"});
    if(String(url).includes("/assets?"))return Response.json([{symbol:"NVDA",name:"NVIDIA",status:"active",exchange:"NASDAQ"}]);
    const u=new URL(url),sym=u.searchParams.get("symbols"),day=u.searchParams.get("start");
    return Response.json({bars:{[sym]:[{t:day+"T05:00:00Z",o:100,c:101}]},next_page_token:null});
  };
  try {
    const connection=await post("/api/connect",{market});
    assert.equal(connection.status,200);
    assert.equal(connection.data.symbol,"AAPL");
    assert.ok(!JSON.stringify(connection.data).includes(market.secret));
    assert.equal((await post("/api/catalog",{market})).data.items[0].symbol,"NVDA");
    const run=await post("/api/backtest",{source:"alpaca",symbol:"NVDA",start:"2024-01-01",end:"2024-01-30",market});
    assert.equal(run.status,200);
    assert.match(run.data.source,/Alpaca/);
    const ai=await post("/api/strategy",{message:"Use moving averages",aiKey:"fake-ai-key"});
    assert.equal(ai.status,200);
    assert.equal(ai.data.mode,"ai");
    assert.ok(!JSON.stringify(ai.data).includes("fake-ai-key"));
  } finally {globalThis.fetch=original;}
});
