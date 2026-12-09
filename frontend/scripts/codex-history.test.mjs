import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join,resolve } from "node:path";
import { createHash,randomUUID } from "node:crypto";
import { CodexTraceArchive } from "../src/features/codex-history/codexTraceArchive.ts";
import { handleCodexHistoryRequest } from "../src/features/codex-history/codexHistoryRequest.ts";
import { CodexProcessStore } from "../src/features/codex-agent/codexProcessStore.ts";
import { LocalSessionStore,localOrigin,sessionLifetime } from "../src/features/local-workspace/localSessionStore.ts";
import { projectCodexMetrics } from "../src/features/metrics/codex/codexMetricsProjection.ts";
import { metricTotal,selectCodexRows,observedDifference } from "../src/features/metrics/codex/codexMetricsModel.ts";
import { handleCodexMetricsRequest } from "../src/features/metrics/codex/codexMetricsRequest.ts";
import { metricsSession } from "./codex-metrics-fixture.mjs";

function fixture(t) {
  const root=mkdtempSync(join(tmpdir(),"cachesec-history-"));
  t.after(()=>{assert.ok(resolve(root).startsWith(resolve(tmpdir())));rmSync(root,{recursive:true,force:true});});
  const traces=join(root,"codex-agent/traces");mkdirSync(traces,{recursive:true});
  function save(owner,{historyKey,createdAt=100,mode="compare",projectId="alpha",events=[],id=randomUUID()}={}) {
    const view={id,snapshotId:randomUUID(),projectId,createdAt,cacheMode:mode,status:"running",events:[]};
    writeFileSync(join(traces,id+".jsonl"),JSON.stringify({owner,historyKey,view})+"\n"+events.map(e=>JSON.stringify(e)).join("\n")+(events.length?"\n":""));
    return id;
  }
  return {root,traces,save,store:new CodexProcessStore(root,root),archive:new CodexTraceArchive(traces)};
}
const request=body=>new Request(localOrigin+"/api/local-control/codex-history",{
  method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});

test("history survives reconnect/restart with the same credential, includes expired legacy owners, excludes other identities",async t=>{
  const f=fixture(t);mkdirSync(join(f.root,"config/control"),{recursive:true});
  writeFileSync(join(f.root,"config/control/access.env"),"CONTROL_REPOSITORY_READ_TOKEN='"+"a".repeat(40)+"'");
  const sessions=new LocalSessionStore(f.root);const {digest}=await sessions.credential();
  const expired=await sessions.createSession(localOrigin,digest,Date.now()-sessionLifetime-1000);
  const other=await sessions.createSession(localOrigin,"other-credential",Date.now());
  const fresh=await sessions.createSession(localOrigin,digest);
  const hash=value=>createHash("sha256").update(value).digest("hex");
  const legacy=f.save(hash(expired.value));f.save(hash(other.value));
  const scope={owner:hash(fresh.value),...await sessions.historyScope(fresh.value,localOrigin)};
  const durable=f.save("previous-cookie",{historyKey:scope.historyKey,createdAt:200});
  assert.deepEqual(f.archive.list(scope).items.map(i=>i.id),[durable,legacy]);
  assert.equal(new CodexTraceArchive(f.traces).read(scope,legacy).status,"closed");
  await assert.rejects(sessions.historyScope(expired.value,localOrigin));
  writeFileSync(join(f.root,"config/control/access.env"),"CONTROL_REPOSITORY_READ_TOKEN='"+"b".repeat(40)+"'");
  await assert.rejects(sessions.historyScope(fresh.value,localOrigin));
  const rotated=await sessions.createSession(localOrigin,(await sessions.credential()).digest);
  const next={owner:hash(rotated.value),...await sessions.historyScope(rotated.value,localOrigin)};
  assert.equal(f.archive.list(next).total,0);
});

test("archive is read-only, never renews or resumes a process and never grants source/command authority",t=>{
  const f=fixture(t),scope={owner:"new",historyKey:"principal-a"};
  const id=f.save("old",{historyKey:scope.historyKey,events:[{kind:"user",data:{text:"old prompt"},at:1}]});
  const view=f.store.historyRead(scope,id);
  assert.equal(view.events[0].data.text,"old prompt");assert.equal(view.status,"closed");
  assert.throws(()=>f.store.read({...scope,token:"x",expires:Date.now()+1000},id),/NOT_FOUND/);
  assert.throws(()=>f.store.command({...scope,token:"x",expires:Date.now()+1000},id,"send","again",randomUUID()),/NOT_FOUND/);
  f.store.active={owner:"old",view:{...view,status:"running"},lease:123};
  assert.equal(f.store.observations(scope)[0].status,"closed");assert.equal(f.store.active.lease,123);
  assert.throws(()=>f.archive.read({owner:"old",historyKey:"other"},id),/NOT_FOUND/);
});

test("history filters and pages every owned mode deterministically without reading foreign payload",t=>{
  const f=fixture(t),scope={owner:"a"};
  for(let i=0;i<35;i++)f.save("a",{createdAt:i,projectId:i%2?"alpha":"beta",mode:i%2?"compare":"off"});
  const foreign=f.save("b");
  writeFileSync(join(f.traces,foreign+".jsonl"),JSON.stringify({owner:"b",view:{id:foreign}})+"\nPRIVATE INVALID PAYLOAD");
  assert.equal(f.archive.list(scope).items.length,30);
  assert.equal(f.archive.list(scope,{offset:30}).items.length,5);
  assert.equal(new Set([...f.archive.list(scope).items,...f.archive.list(scope,{offset:30}).items].map(i=>i.id)).size,35);
  assert.deepEqual(f.archive.list(scope).projects,["alpha","beta"]);
  assert.equal(f.archive.list(scope,{project:"alpha",mode:"off"}).total,0);
  assert.equal(f.archive.list(scope,{mode:"off"}).total,18);
  assert.throws(()=>f.archive.read(scope,foreign),/NOT_FOUND/);
});

test("history checks current authority before/after reads, rejects commands and browser-supplied identity",async t=>{
  const f=fixture(t),scope={owner:"a",historyKey:"a"},id=f.save("a",{historyKey:"a"});
  const denied=async()=>{throw Object.assign(Error("private credential"),{status:403});};
  assert.equal((await handleCodexHistoryRequest(request({action:"list"}),denied,f.store)).status,403);
  for(const body of [{action:"send",id},{action:"list",owner:"a"},{action:"list",historyKey:"a"},
    {action:"list",project:"../escape"},{action:"list",offset:-1},{action:"read",id:"../escape"},
    {action:"list",command:"shell"},{action:"read",id,padding:"x".repeat(2100)}])
    assert.equal((await handleCodexHistoryRequest(request(body),async()=>scope,f.store)).status,400);
  let checks=0;
  const response=await handleCodexHistoryRequest(request({action:"read",id}),async()=>++checks===1?scope:denied(),f.store);
  assert.equal(response.status,403);assert.ok(!(await response.text()).includes(id));
  checks=0;
  const changed=await handleCodexHistoryRequest(request({action:"read",id}),async()=>({...scope,historyKey:++checks===1?"a":"b"}),f.store);
  assert.equal(changed.status,403);
  const ok=await handleCodexHistoryRequest(request({action:"list"}),async()=>scope,f.store);
  assert.equal(ok.headers.get("cache-control"),"no-store");
  assert.ok(!JSON.stringify(await ok.json()).includes("historyKey"));
});

test("selected historical metrics can read a session older than the latest thirty without an open snapshot",async t=>{
  const f=fixture(t),scope={owner:"new",historyKey:"principal",token:"PRIVATE",expires:Date.now()+10000};
  const session=metricsSession();
  const id=f.save("old",{historyKey:scope.historyKey,createdAt:1,events:session.events});
  for(let i=0;i<31;i++)f.save("old",{historyKey:scope.historyKey,createdAt:10+i});
  assert.ok(!f.store.observations(scope).some(item=>item.id===id));
  const result=await handleCodexMetricsRequest(request({action:"list",sessionId:id}),async()=>scope,f.store);
  assert.equal(result.status,200);const feed=await result.json();assert.equal(feed.sessions.length,1);
  assert.equal(feed.sessions[0].id,id);assert.equal(feed.sessions[0].runs.length,2);
  assert.ok(!JSON.stringify(feed).includes("PRIVATE"));
  assert.throws(()=>f.store.observations({...scope,historyKey:"foreign"},id),/NOT_FOUND/);
});

test("single-thread history derives cumulative-token deltas and actual tool outcomes without inventing model calls or a paired baseline",()=>{
  const event=(kind,data,at)=>({kind,data,at});
  const session={id:randomUUID(),snapshotId:randomUUID(),createdAt:1,cacheMode:"off",status:"closed",events:[
    event("ready",{model:"fixture-model"},0),event("user",{text:"PRIVATE"},1),
    event("turn",{status:"inProgress"},2),event("usage",{total:{inputTokens:100,outputTokens:10}},3),
    event("usage",{total:{inputTokens:120,outputTokens:20}},4),
    event("tool_end",{call_id:"one",success:true},4),event("turn",{status:"completed"},5),
    event("user",{text:"second"},6),event("turn",{status:"inProgress"},6),
    event("usage",{total:{inputTokens:150,outputTokens:25}},7),event("turn",{status:"failed"},8)]};
  const projected=projectCodexMetrics(session),rows=selectCodexRows([projected]);
  assert.equal(rows.length,2);assert.equal(metricTotal(rows,"off","inputTokens").value,150);
  assert.equal(rows[1].branches.off.inputTokens,30);assert.equal(rows[0].branches.off.toolSucceeded,1);
  assert.equal(rows[0].branches.off.requests,null);assert.equal(rows[0].branches.verified.status,"not_started");
  assert.equal(rows[1].status,"failed");assert.equal(observedDifference(rows,"tokens"),null);
  assert.ok(!JSON.stringify(projected).includes("PRIVATE"));
  session.events=session.events.filter(event=>event.kind!=="usage");
  assert.equal(projectCodexMetrics(session).runs[1].branches.off.inputTokens,null);
});
