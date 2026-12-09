import assert from "node:assert/strict";
import { metricsSession } from "./codex-metrics-fixture.mjs";
import { projectCodexMetrics } from "../src/features/metrics/codex/codexMetricsProjection.ts";

export async function checkCodexHistory({cdp,navigate,evaluate,waitFor,click,screenshot,live=false}) {
  const pair=metricsSession();
  pair.events=pair.events.map(event=>event.kind==="user"?{...event,data:{...event.data,text:"History prompt"}}
    :event.kind==="message"?{...event,data:{...event.data,text:"History answer"}}:event);
  // Two branches, a one-thread legacy session, and >30 sessions exercise archive pagination/deep links.
  const single={id:"dddddddd-dddd-4ddd-8ddd-dddddddddddd",snapshotId:pair.id,createdAt:500,projectId:"beta",
    cacheMode:"off",status:"closed",events:[{kind:"ready",data:{model:"fixture-model"},at:0},
      {kind:"user",data:{text:"Legacy prompt"},at:1},{kind:"turn",data:{status:"inProgress"},at:2},
      {kind:"tool_start",data:{call_id:"read",tool:"read_file",arguments:{path:"demo.py"}},at:3},
      {kind:"tool_end",data:{call_id:"read",success:true,result:{content:"demo source"}},at:4},
      {kind:"usage",data:{total:{inputTokens:42,outputTokens:8}},at:4},
      {kind:"message",data:{id:"answer",text:"Legacy answer"},at:4},
      {kind:"turn",data:{status:"completed"},at:5}]};
  const views=[pair,...Array.from({length:30},(_,i)=>({...pair,
    id:`eeeeeeee-eeee-4eee-8eee-${String(i).padStart(12,"0")}`,createdAt:900-i})),single];
  const script=await cdp("Page.addScriptToEvaluateOnNewDocument",{source:`(() => {
    const original=window.fetch.bind(window);
    const state=window.__codexHistory={views:${JSON.stringify(views)},calls:[],denied:false,live:${live}};
    window.fetch=async(input,init={})=>{
      const path=new URL(typeof input==='string'?input:input.url,location.href).pathname;
      if(!path.startsWith('/api/local-control/'))return original(input,init);
      const body=init.body?JSON.parse(init.body):{};state.calls.push({path,...body});
      if(state.live)return original(input,init);
      if(path.endsWith('/session'))return Response.json({connected:true});
      if(path.endsWith('/projects'))return Response.json({data:[]});
      if(path.endsWith('/codex-agent')&&body.action==='close')return Response.json({});
      if(state.denied)return Response.json({error:'PRIVATE'},{status:403});
      if(path.endsWith('/codex-history')){
        if(body.action==='read')return Response.json(state.views.find(v=>v.id===body.id));
        const filtered=state.views.filter(v=>(!body.project||v.projectId===body.project)&&(!body.mode||v.cacheMode===body.mode));
        const offset=body.offset||0;
        return Response.json({items:filtered.slice(offset,offset+30).map(({events,...v})=>v),projects:['alpha','beta'],total:filtered.length,offset,limit:30});
      }
      if(path.endsWith('/codex-metrics'))return Response.json({version:1,limit:30,sessions:
        state.views.filter(v=>!body.sessionId||v.id===body.sessionId).slice(0,30).map(v=>state.projected[v.id])});
      throw Error('Unexpected request: '+path);
    };
    state.projected=${JSON.stringify(Object.fromEntries(views.map(v=>[v.id,projectCodexMetrics(v)])))};
  })()`});
  const list="document.querySelector('.codex-history-list')";
  async function select(id,value){await evaluate(`(() => {const el=document.getElementById('${id}');el.value=${JSON.stringify(value)};el.dispatchEvent(new Event('change',{bubbles:true}));})()`);}
  try {
    await navigate('/history');
    await waitFor(`!!${list}`);
    if(live){
      const count=await evaluate(`${list}.querySelector('h2').textContent`);
      console.log('Lịch sử live: '+count);
      assert.ok(await evaluate(`${list}.querySelectorAll(':scope > button').length>0`),'Expected existing local history');
      await waitFor("!!document.querySelector('.codex-history-details')");
      const countItems=await evaluate(`${list}.querySelectorAll(':scope > button').length`);
      let recorded=false;
      for(let index=0;index<countItems;index++){
        const prefix=await evaluate(`${list}.querySelectorAll(':scope > button')[${index}].querySelector('small').textContent`);
        await evaluate(`${list}.querySelectorAll(':scope > button')[${index}].click()`);
        await waitFor(`document.querySelector('.codex-history-provenance dd code')?.textContent.startsWith('${prefix}')`);
        if(await evaluate("!!document.querySelector('.codex-history-traces')")){recorded=true;break;}
      }
      assert.ok(recorded,'Expected at least one recorded local comparison');
      await evaluate("[...document.querySelectorAll('[aria-label=\"Chi tiết lịch sử Codex\"] button')].find(b=>b.textContent==='Số liệu').click()");
      await waitFor("document.querySelector('.codex-history-details .metrics-kpi > strong')?.textContent!=='0' && !!document.querySelector('.codex-history-details .codex-run-table')");
      assert.ok(await evaluate("document.querySelectorAll('.codex-history-details .codex-run-table tbody tr').length>0"));
      await screenshot('codex-history-live-metrics.png');
      await evaluate("[...document.querySelectorAll('[aria-label=\"Chi tiết lịch sử Codex\"] button')].find(b=>b.textContent==='Hội thoại & tool').click()");
    }else{
      assert.equal(await evaluate(`${list}.querySelectorAll(':scope > button').length`),30);
      await waitFor("!!document.querySelector('.codex-history-details')");
      assert.ok(await evaluate("document.querySelector('.codex-history-details').textContent.includes('History answer')"));
      const columns=await evaluate("[...document.querySelectorAll('.codex-history-traces > section')].map(el=>({x:el.getBoundingClientRect().x,y:el.getBoundingClientRect().y}))");
      assert.equal(columns.length,2);assert.equal(columns[0].y,columns[1].y);assert.ok(columns[1].x>columns[0].x);
      await evaluate("[...document.querySelectorAll('.codex-history-list button')].find(b=>b.textContent==='Sau').click()");
      await waitFor(`${list}.querySelectorAll(':scope > button').length===2`);
      await click('.codex-history-list > button:last-of-type');
      await waitFor("document.querySelector('.codex-history-details')?.textContent.includes('Legacy answer')");
      await click('.codex-history-details .codex-tool summary');
      assert.ok(await evaluate("document.querySelector('.codex-history-details').textContent.includes('demo source')"));
      await evaluate("[...document.querySelectorAll('[aria-label=\"Chi tiết lịch sử Codex\"] button')].find(b=>b.textContent==='Số liệu').click()");
      await waitFor("!!document.querySelector('[data-codex-metrics-view=off] .metrics-kpi')");
      assert.ok(await evaluate("document.querySelector('[data-codex-metrics-view=off]').textContent.includes('42 / 8')"));
      await select('codex-history-project','alpha');await waitFor(`${list}.querySelector('h2').textContent==='31 phiên'`);
      await select('codex-history-mode','off');await waitFor(`${list}.querySelector('h2').textContent==='0 phiên'`);
      await navigate('/history?session='+single.id);
      await waitFor("document.querySelector('.codex-history-details')?.textContent.includes('Legacy answer')");
      await evaluate("[...document.querySelectorAll('.codex-history-details a')].find(a=>a.textContent==='Mở số liệu').click()");
      await waitFor("!!document.querySelector('[data-metrics-source=codex-agent] .codex-run-table')");
      assert.equal(await evaluate("document.getElementById('codex-metrics-session').value"),single.id);
      assert.ok(await evaluate("document.querySelector('.codex-run-details').textContent.includes('42')"));
      await navigate('/history');await waitFor("!!document.querySelector('.codex-history-details')");
    }
    for(const [width,height] of [[1440,1000],[390,844]]){
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768});
      assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
      await screenshot(`codex-history${live?'-live':''}-${width}.png`);
    }
    if(!live){
      await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
      await evaluate("window.__codexHistory.denied=true;[...document.querySelectorAll('.codex-history > header button')].find(b=>b.textContent==='Tải lại').click()");
      await waitFor("!!document.querySelector('.codex-history [role=alert]') && !document.querySelector('.codex-history-details') && !document.querySelector('.codex-history-list')");
      assert.ok(!(await evaluate("document.querySelector('.codex-history').textContent")).includes('PRIVATE'));
    }
    assert.equal(await evaluate("window.__codexHistory.calls.some(c=>['start','send','stop'].includes(c.action))"),false);
    console.log(`Đạt: lịch sử Codex ${live?'dữ liệu local thật, chỉ đọc':'API fixtures, bộ lọc/phân trang/deep link, trace/tool và token phiên đơn, thu hồi quyền'}, desktop/mobile; không gọi model.`);
  } finally {await cdp('Page.removeScriptToEvaluateOnNewDocument',{identifier:script.identifier});}
}
