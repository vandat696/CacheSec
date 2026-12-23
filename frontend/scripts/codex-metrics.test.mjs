import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync,mkdirSync,writeFileSync,rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join,resolve } from "node:path";
import { randomUUID } from "node:crypto";
import { metricsSession,metricsFeed } from "./codex-metrics-fixture.mjs";
import { projectCodexMetrics } from "../src/features/metrics/codex/codexMetricsProjection.ts";
import { metricTotal,selectCodexRows,cacheCounts,replacementRate,codexComparisonRows,observedDifference,cumulativeDifferences } from "../src/features/metrics/codex/codexMetricsModel.ts";
import { handleCodexMetricsRequest } from "../src/features/metrics/codex/codexMetricsRequest.ts";
import { readCodexMetrics } from "../src/features/metrics/codex/codexMetricsClient.ts";
import { metricsCsv } from "../src/features/metrics/codex/codexMetricsExport.ts";
import { CodexProcessStore } from "../src/features/codex-agent/codexProcessStore.ts";
import { getTrendSegments } from "../src/features/metrics/metricsTrendModel.ts";

test("Codex numeric projection separates branch/run IDs and excludes all prompt/source/tool payload",()=>{
  const data=projectCodexMetrics(metricsSession());
  assert.equal(data.runs.length,2);
  assert.equal(data.runs[0].branches.off.requests,3);
  assert.equal(data.runs[0].branches.verified.requests,2);
  assert.equal(data.runs[0].branches.verified.bypassed,1);
  assert.equal(data.runs[1].stepStatesMatch,false);
  for(const run of data.runs)for(const branch of Object.values(run.branches)){
    assert.equal(branch.toolSucceeded,1);assert.equal(branch.fileSaves,1);
  }
  const payload=JSON.stringify(data);
  for(const text of ["PRIVATE","private/path.py","must-not-export"])assert.ok(!payload.includes(text));
});

test("local advice is counted independently of exact hits and legacy runs",()=>{
  const session=metricsSession();
  const first=session.events.find(event=>event.kind==="comparison_summary");
  for (const branch of first.data.branches) {
    branch.cache_strategy="experience";
    branch.inference_bypassed=0;
    branch.admitted=0;
    branch.model_requests=3;
    branch.timings_ms.advice_ms=2.5;
    branch.cache_reasons=branch.branch==="verified" ? {experience_advice_sent:2,no_experience_advice:1} : {cache_disabled:3};
  }
  for(const {kind,data} of session.events) {
    if(kind==="model_request" && data.run_id==="run-1" && data.branch==="verified") {
      data.match_kind="experience";
      data.model_dispatched=true;
      data.cache_outcome="experience";
    }
  }
  session.events.splice(session.events.indexOf(first),0,{kind:"advice_turn_outcome",at:10,
    data:{run_id:"run-1",branch:"verified",accepted_requests:2,first_tool_choices:2,matched_first_choices:1}});
  const rows=selectCodexRows([projectCodexMetrics(session)]);
  const current=rows[0].branches.verified;
  assert.equal(current.adviceRequests,2);
  assert.equal(current.firstChoices,2);
  assert.equal(current.matchedChoices,1);
  assert.equal(current.adviceMs,2.5);
  assert.equal(current.hits,null);
  assert.equal(current.misses,null);
  assert.equal(current.bypassed,0);
  assert.equal(rows[1].branches.verified.adviceRequests,null);
  assert.equal(rows[1].branches.verified.hits,1);
  assert.equal(observedDifference(rows,"requests"),null);
  const keys=codexComparisonRows([rows[0]]).map(row=>row.key);
  assert.ok(keys.includes("adviceRequests") && !keys.includes("bypassed"));
  assert.ok(metricsCsv(rows).includes('"experience_only"'));
});

test("totals use per-step token deltas, preserve missing values and report coverage",()=>{
  const rows=selectCodexRows(metricsFeed().sessions);
  assert.deepEqual(metricTotal(rows,"off","requests"),{value:6,observed:2,total:3});
  assert.deepEqual(metricTotal(rows,"verified","inputTokens"),{value:125,observed:2,total:3});
  assert.equal(replacementRate(rows),"33,3%");
  assert.equal(cacheCounts(rows),undefined);
  const alpha=selectCodexRows(metricsFeed().sessions,"alpha");
  assert.deepEqual(cacheCounts(alpha),{hit:2,miss:4,rejected:0});
  const total=codexComparisonRows(rows).find(row=>row.key==="requests");
  assert.equal(total.values["no-cache"].value,null);
  assert.equal(total.values["no-cache"].text,"6 (2/3 bước) lượt");
  assert.equal(total.comparable,false);
});

test("failed and unstarted branches stay in the denominator and never invent zero",()=>{
  const projected=projectCodexMetrics(metricsSession({failed:true}));
  assert.equal(projected.runs[0].status,"failed");
  assert.equal(projected.runs[0].branches.off.status,"failed");
  assert.equal(projected.runs[0].branches.verified.status,"not_started");
  assert.equal(projected.runs[0].branches.verified.requests,null);
  assert.equal(projected.runs[0].branches.verified.toolFailed,null);
});

test("observed differences require complete matched cohorts and keep negative deltas",()=>{
  const rows=selectCodexRows(metricsFeed().sessions,"alpha");
  assert.equal(observedDifference(rows,"requests"),2);
  assert.equal(observedDifference(rows,"durationMs"),400);
  assert.equal(observedDifference(rows,"tokens"),0);
  rows[0].branches.verified.requests=10;
  assert.equal(observedDifference(rows,"requests"),-6);
  rows[1].status="failed";
  assert.equal(observedDifference(rows,"requests"),null);
  assert.equal(observedDifference(selectCodexRows(metricsFeed().sessions),"requests"),null);
});

test("an incomplete live run derives actual dispatch including errors and reports missing timing",()=>{
  const session=metricsSession();session.status="running";
  session.events=session.events.filter(event=>!["comparison_summary","branch_summary"].includes(event.kind));
  const projected=projectCodexMetrics(session);
  assert.equal(projected.runs[0].status,"running");
  assert.equal(projected.runs[0].branches.off.requests,3);
  assert.equal(projected.runs[0].branches.off.durationMs,null);
  assert.equal(projected.runs[0].branches.off.inputTokens,null);
  session.status="closed";
  assert.equal(projectCodexMetrics(session).runs[0].status,"incomplete");
});

const owner={owner:"browser-a",token:"PRIVATE-TOKEN",expires:Date.now()+100000};
const request=(body)=>new Request("http://127.0.0.1:3000/api/local-control/codex-metrics",{
  method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
test("metrics authorizes before access and again before return, never accepts scope/paths/commands",async()=>{
  let calls=0;
  const store={observations(given){assert.equal(given,owner);calls++;return [metricsSession()];}};
  for(const body of [{action:"start"},{action:"list",owner:"other"},{action:"list",root:"C:/private"},
    {action:"list",id:randomUUID()},{action:"list",padding:"x".repeat(2100)}]){
    assert.equal((await handleCodexMetricsRequest(request(body),async()=>owner,store)).status,400);
  }
  assert.equal(calls,0);
  const denied=async()=>{throw Object.assign(Error("PRIVATE"),{status:403});};
  assert.equal((await handleCodexMetricsRequest(request({action:"list"}),denied,store)).status,403);
  assert.equal(calls,0);
  let checks=0;
  const revoked=await handleCodexMetricsRequest(request({action:"list"}),async()=>++checks===1?owner:denied(),store);
  assert.equal(revoked.status,403);assert.ok(!(await revoked.text()).includes(owner.token));
  const ok=await handleCodexMetricsRequest(request({action:"list"}),async()=>owner,store);
  assert.equal(ok.status,200);assert.equal(ok.headers.get("Cache-Control"),"no-store");
  assert.ok(!JSON.stringify(await ok.json()).includes("PRIVATE"));
});

test("owned persisted observations survive restart without source snapshots and never renew a process lease",()=>{
  const root=mkdtempSync(join(tmpdir(),"cachesec-metrics-"));
  try {
    const traces=join(root,"codex-agent/traces");mkdirSync(traces,{recursive:true});
    for(const [who,mode] of [[owner.owner,"compare"],["other","compare"],[owner.owner,"off"]]){
      const session={...metricsSession(),id:randomUUID(),cacheMode:mode};
      writeFileSync(join(traces,session.id+".jsonl"),JSON.stringify({owner:who,view:{...session,events:[]}})+"\n"+
        session.events.map(event=>JSON.stringify(event)).join("\n")+"\n");
    }
    const store=new CodexProcessStore(root,root);
    const views=store.observations(owner);assert.equal(views.length,2);
    store.active={owner:owner.owner,view:{...views[0],status:"running"},lease:123};
    assert.equal(store.observations(owner)[0].status,"running");assert.equal(store.active.lease,123);
    assert.equal(new CodexProcessStore(root,root).observations(owner)[0].status,"closed");
    const foreign=randomUUID();
    writeFileSync(join(traces,foreign+".jsonl"),JSON.stringify({owner:"other",view:{id:foreign,cacheMode:"compare",createdAt:100}})+"\nINVALID EVENT BODY");
    assert.equal(store.observations(owner).length,2);
  } finally {
    assert.ok(resolve(root).startsWith(resolve(tmpdir())+"\\")||resolve(root).startsWith(resolve(tmpdir())+"/"));
    rmSync(root,{recursive:true,force:true});
  }
});

test("real JSONL store flows through the authorized metrics handler and client after restart",async()=>{
  const root=mkdtempSync(join(tmpdir(),"cachesec-metrics-pipeline-"));
  const before=globalThis.fetch;
  try{
    const traces=join(root,"codex-agent/traces");mkdirSync(traces,{recursive:true});
    const session=metricsSession();
    writeFileSync(join(traces,session.id+".jsonl"),JSON.stringify({owner:owner.owner,view:{...session,events:[]}})+"\n"+
      session.events.map(event=>JSON.stringify(event)).join("\n")+"\n");
    const store=new CodexProcessStore(root,root);
    globalThis.fetch=async(_url,init)=>handleCodexMetricsRequest(request(JSON.parse(init.body)),async()=>owner,store);
    const feed=await readCodexMetrics(new AbortController().signal);
    const rows=selectCodexRows(feed.sessions);
    assert.equal(rows.length,2);assert.equal(metricTotal(rows,"off","inputTokens").value,125);
    assert.ok(!JSON.stringify(feed).includes("PRIVATE"));
  }finally{
    globalThis.fetch=before;
    assert.ok(resolve(root).startsWith(resolve(tmpdir())+"\\")||resolve(root).startsWith(resolve(tmpdir())+"/"));
    rmSync(root,{recursive:true,force:true});
  }
});

test("only the newest thirty owned sessions are returned, with no foreign event parsing",()=>{
  const root=mkdtempSync(join(tmpdir(),"cachesec-metrics-limit-"));
  try{
    const traces=join(root,"codex-agent/traces");mkdirSync(traces,{recursive:true});
    for(let index=0;index<35;index++){
      const session={...metricsSession(),id:randomUUID(),createdAt:index+1,events:[]};
      writeFileSync(join(traces,session.id+".jsonl"),JSON.stringify({owner:owner.owner,view:session})+"\n");
    }
    const data=new CodexProcessStore(root,root).observations(owner);
    assert.equal(data.length,30);assert.equal(data[0].createdAt,35);assert.equal(data.at(-1).createdAt,6);
  }finally{
    assert.ok(resolve(root).startsWith(resolve(tmpdir())+"\\")||resolve(root).startsWith(resolve(tmpdir())+"/"));
    rmSync(root,{recursive:true,force:true});
  }
});

test("metrics client rejects negative counters and missing branches, keeps server errors private",async()=>{
  const before=globalThis.fetch;
  try {
    globalThis.fetch=async()=>Response.json(metricsFeed());
    assert.equal((await readCodexMetrics(new AbortController().signal)).sessions.length,2);
    const invalid=metricsFeed();invalid.sessions[0].runs[0].branches.off.requests=-1;
    globalThis.fetch=async()=>Response.json(invalid);
    await assert.rejects(readCodexMetrics(new AbortController().signal),/định dạng/);
    const missing=metricsFeed();delete missing.sessions[0].runs[0].branches.verified;
    globalThis.fetch=async()=>Response.json(missing);
    await assert.rejects(readCodexMetrics(new AbortController().signal),/định dạng/);
    globalThis.fetch=async()=>Response.json({error:"PRIVATE TOKEN"},{status:403});
    await assert.rejects(readCodexMetrics(new AbortController().signal),error=>!error.message.includes("PRIVATE"));
  } finally {globalThis.fetch=before;}
});

test("exports carry scoped run/branch provenance, retain empty missing cells and neutralize CSV formulas",()=>{
  const rows=selectCodexRows(metricsFeed().sessions,"beta");rows[0].projectId="=FORMULA";
  const csv=metricsCsv(rows);
  assert.ok(csv.includes("'="));assert.ok(!csv.includes("PRIVATE"));
  assert.ok(csv.includes('"requests"'));assert.ok(csv.includes('"off"'));assert.ok(csv.includes('"verified"'));
});

test("trend does not connect different sessions or bridge missing observations",()=>{
  const points=[{group:"a",query:1,values:{cache:10}},{group:"a",query:2,values:{cache:null}},
    {group:"a",query:3,values:{cache:12}},{group:"b",query:4,values:{cache:13}}];
  assert.deepEqual(getTrendSegments(points,"cache"),[[{query:1,value:10}],[{query:3,value:12}],[{query:4,value:13}]]);
});

test("cumulative costs include startup, later regressions and missing steps",()=>{
  const sample=selectCodexRows([projectCodexMetrics(metricsSession())])[0];
  const rows=[-10,12,-4,2,3].map((delta,i)=>({
    ...sample,step:i+1,branches:{...sample.branches,verified:{
      ...sample.branches.verified,experienceOnly:true,inputTokens:100-delta
    }}
  }));
  const costs=cumulativeDifferences(rows);
  assert.deepEqual(costs.tokens,{values:[-10,2,-2,0,3],recovery:4});
  assert.equal(costs.time.recovery,null);
  assert.equal(cumulativeDifferences(rows.slice(1)),null);
  rows[1].branches.verified.inputTokens=null;
  assert.deepEqual(cumulativeDifferences(rows).tokens,{values:[-10,null,null,null,null],recovery:null});
  assert.equal(cumulativeDifferences(rows).time.values[4],1000);
  rows[2].status="failed";
  assert.equal(cumulativeDifferences(rows).time.values[4],null);
  rows[2].sessionId="different";
  assert.equal(cumulativeDifferences(rows),null);
});
