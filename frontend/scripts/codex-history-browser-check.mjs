import assert from "node:assert/strict";
import { metricsSession } from "./codex-metrics-fixture.mjs";
import { projectCodexMetrics } from "../src/features/metrics/codex/codexMetricsProjection.ts";

// Browser fixtures only; the live variant only opens a repo and reads existing traces.
export async function checkCodexHistory({cdp,navigate,evaluate,waitFor,click,fill,screenshot,live=false}) {
  const pair=metricsSession();
  pair.events=pair.events.map(event=>event.kind==="message"?{...event,data:{...event.data,text:"Archived answer"}}:event);
  pair.events.push({kind:"local_change",at:30,data:{branch:"off",run_id:"run-2",path:"old.py",content:"old source"}});
  const single={id:"dddddddd-dddd-4ddd-8ddd-dddddddddddd",snapshotId:pair.id,createdAt:500,projectId:"alpha",cacheMode:"off",status:"closed",
    events:[{kind:"ready",data:{model:"fixture-model"},at:0},{kind:"user",data:{text:"Legacy prompt"},at:1},
      {kind:"turn",data:{status:"inProgress"},at:2},{kind:"usage",data:{total:{inputTokens:42,outputTokens:8}},at:3},
      {kind:"message",data:{id:"answer",text:"Legacy answer"},at:4},{kind:"turn",data:{status:"completed"},at:5}]};
  const views=[pair,...Array.from({length:30},(_,i)=>({...pair,id:`eeeeeeee-eeee-4eee-8eee-${String(i).padStart(12,"0")}`,createdAt:900-i})),single];
  const script=await cdp("Page.addScriptToEvaluateOnNewDocument",{source:`(() => {
    const original=window.fetch.bind(window),id=${JSON.stringify(pair.id)};
    const state=window.__codexHistory={views:${JSON.stringify(views)},calls:[],denied:false,current:null,live:${live}};
    const repository={tenant_id:id,repo_id:id,repository_identity:'fixture',authority_epoch:1};
    const snapshot={snapshot_id:id,repository_identity:'fixture',source_profile_digest:'sha256:'+'a'.repeat(64),manifest_digest:'sha256:'+'b'.repeat(64),files:[]};
    const envelope=data=>({data,meta:{contract_version:'v0.2',identity_mode:'fixture',request_id:id}});
    window.fetch=async(input,init={})=>{
      const path=new URL(typeof input==='string'?input:input.url,location.href).pathname;
      if(!path.startsWith('/api/local-control/'))return original(input,init);
      const body=init.body?JSON.parse(init.body):{};state.calls.push({path,...body});
      if(state.live)return original(input,init);
      if(path.endsWith('/session'))return Response.json({connected:true});
      if(path.endsWith('/projects')){
        if(body.action==='list')return Response.json(envelope([{id:'alpha',name:'Alpha'}]));
        if(body.action==='open')return Response.json(envelope({project_id:'alpha',repository,snapshot}));
        throw Error('Unexpected project mutation');
      }
      if(path.endsWith('/codex-agent')){
        if(body.action==='list')return Response.json([]);
        if(body.action==='start')state.current={id:body.id,snapshotId:body.snapshotId,projectId:body.projectId,createdAt:2000,cacheMode:body.cacheMode,status:'ready',events:[]};
        if(body.action==='send')throw Error('History must not send prompts');
        return Response.json(state.current||{});
      }
      if(state.denied)return Response.json({error:'PRIVATE'},{status:403});
      if(path.endsWith('/codex-history')){
        if(body.action==='read')return Response.json(state.views.find(v=>v.id===body.id));
        const filtered=state.views.filter(v=>!body.project||v.projectId===body.project),offset=body.offset||0;
        return Response.json({items:filtered.slice(offset,offset+30).map(({events,...v})=>v),projects:['alpha'],total:filtered.length,offset,limit:30});
      }
      if(path.endsWith('/codex-metrics'))return Response.json({version:1,limit:30,sessions:state.views.filter(v=>!body.sessionId||v.id===body.sessionId).slice(0,30).map(v=>state.projected[v.id])});
      throw Error('Unexpected request: '+path);
    };
    state.projected=${JSON.stringify(Object.fromEntries(views.map(v=>[v.id,projectCodexMetrics(v)])))};
  })()`});
  const select="document.querySelector('.codex-agent select[aria-label=\"Lịch sử Codex\"]')";
  async function choose(id){await evaluate(`(() => {const el=${select};el.value=${JSON.stringify(id)};el.dispatchEvent(new Event('change',{bubbles:true}));})()`);}
  try {
    await navigate('/workspace');
    await waitFor("document.querySelectorAll('.repository-start .repository-picker-list button').length>0");
    assert.equal(await evaluate("!!document.querySelector('.sidebar a[href=\"/history\"]')"),false);
    await evaluate(`(() => {const buttons=[...document.querySelectorAll('.repository-start .repository-picker-list button')];
      const target=buttons.find(b=>b.textContent.includes(${JSON.stringify(live?'quotation':'Alpha')}));if(!target)throw Error('Repo unavailable');target.click();})()`);
    await waitFor(`${select}?.options.length>1`);
    if(live){
      console.log('Phiên trong thanh chat (repo quotation): '+await evaluate(`${select}.options.length-1`));
      const ids=await evaluate(`[...${select}.options].filter(o=>o.value&&o.value!=='more').map(o=>o.value)`);
      let recorded=false;
      for(const id of ids){
        await choose(id);await waitFor(`document.querySelector('.codex-agent .codex-state')?.textContent==='Chỉ xem' && !!document.querySelector('.codex-session-bar a[href="/metrics?session=${id}"]')`);
        if(await evaluate("!!document.querySelector('.codex-agent .dev-message.assistant')")){recorded=true;break;}
      }
      assert.ok(recorded,'Expected an existing local conversation');
    }else{
      await evaluate("[...document.querySelectorAll('.codex-agent > header button')].find(b=>b.textContent==='Phiên mới').click()");
      await waitFor("document.querySelector('.codex-agent .codex-state')?.textContent==='Sẵn sàng'");
      const current=await evaluate("window.__codexHistory.current.id");
      await fill('.codex-agent textarea','Keep this draft');
      await choose(pair.id);await waitFor("document.querySelector('.codex-agent .codex-state')?.textContent==='Chỉ xem'");
      assert.ok(await evaluate("document.querySelector('.codex-agent .dev-messages').textContent.includes('Archived answer')"));
      assert.equal(await evaluate("document.querySelector('.codex-agent textarea').disabled"),true);
      assert.equal(await evaluate("document.querySelector('.codex-agent button[type=submit]').disabled"),true);
      assert.equal(await evaluate("document.querySelector('#workspace-codex-comparison').textContent.includes('Mở bản sửa')"),false);
      await click('.codex-branch-tabs button:nth-child(2)');
      assert.ok(await evaluate("document.querySelector('.codex-agent .dev-messages').textContent.includes('Archived answer')"));
      await evaluate("[...document.querySelectorAll('.codex-session-bar button')].find(b=>b.textContent==='Phiên hiện tại').click()");
      await waitFor("document.querySelector('.codex-agent .codex-state')?.textContent==='Sẵn sàng'");
      assert.equal(await evaluate(`${select}.value`),current);
      assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),'Keep this draft');
      assert.equal(await evaluate("document.querySelector('.codex-agent textarea').disabled"),false);
      assert.equal(await evaluate("window.__codexHistory.calls.filter(c=>c.action==='close').length"),0);
      await choose('more');await waitFor(`${select}.querySelector('option[value="${single.id}"]')!==null`);
      await choose(single.id);await waitFor("document.querySelector('.codex-agent .dev-messages').textContent.includes('Legacy answer')");
      await click('[aria-label="Tải lại lịch sử"]');
      await waitFor(`${select}.querySelector('option[value="more"]')!==null`);
      assert.equal(await evaluate(`${select}.value`),single.id);
    }
    for(const [width,height] of [[1440,1000],[390,844]]){
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768});
      await evaluate("document.querySelector('.codex-agent').scrollIntoView({block:'start'})");
      assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
      await screenshot(`codex-history-chat${live?'-live':''}-${width}.png`);
    }
    await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    const selected=await evaluate(`${select}.value`);
    await click('.codex-session-bar a[href^="/metrics?session="]');
    await waitFor("!!document.querySelector('[data-metrics-source=codex-agent] .codex-run-table')");
    assert.equal(await evaluate("document.getElementById('codex-metrics-session').value"),selected);
    if(!live){
      assert.ok(await evaluate("document.querySelector('.codex-run-details').textContent.includes('42')"));
      await click('.sidebar a[href="/workspace"]');
      await waitFor("location.pathname==='/workspace'");
      await evaluate("window.__codexHistory.denied=true;document.querySelector('[aria-label=\"Tải lại lịch sử\"]').click()");
      await waitFor("document.querySelector('.codex-agent .codex-state')?.textContent!=='Chỉ xem' && !!document.querySelector('.codex-agent [role=alert]')");
      assert.ok(!(await evaluate("document.querySelector('.codex-agent').textContent")).includes('PRIVATE'));
      assert.equal(await evaluate("window.__codexHistory.calls.filter(c=>c.action==='start').length"),1);
    }
    assert.equal(await evaluate("window.__codexHistory.calls.some(c=>['send','stop'].includes(c.action))"),false);
    console.log(`Đạt: lịch sử trong thanh chat ${live?'dữ liệu local thật':'API fixtures, tải thêm, chỉ xem, giữ phiên/nháp và chặn patch cũ'}, số liệu, desktop/mobile; không gọi model.`);
  } finally {await cdp('Page.removeScriptToEvaluateOnNewDocument',{identifier:script.identifier});}
}
