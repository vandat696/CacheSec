import assert from "node:assert/strict";
import { metricsFeed, metricsSession } from "./codex-metrics-fixture.mjs";
import { projectCodexMetrics } from "../src/features/metrics/codex/codexMetricsProjection.ts";

// Owned numeric trace fixtures; no model, database, shell tools or source writes.
export async function checkCodexDashboard({cdp,navigate,evaluate,waitFor,click,screenshot}) {
  const feed=metricsFeed();
  feed.sessions[1].runs[0].model="fixture-other";
  feed.sessions.push(projectCodexMetrics(metricsSession({id:"cccccccc-cccc-4ccc-8ccc-cccccccccccc",projectId:"gamma",failed:true})));
  const script=await cdp("Page.addScriptToEvaluateOnNewDocument",{source:`(() => {
    const original=window.fetch.bind(window);
    const state=window.__codexDashboard={feed:${JSON.stringify(feed)},denied:false,calls:[],downloads:[]};
    const create=URL.createObjectURL.bind(URL);
    URL.createObjectURL=blob=>{state.blob=blob;return create(blob);};
    const anchorClick=HTMLAnchorElement.prototype.click;
    HTMLAnchorElement.prototype.click=function(){if(this.download){state.downloads.push(this.download);return;}anchorClick.call(this);};
    window.fetch=async(input,init={})=>{
      const path=new URL(typeof input==='string'?input:input.url,location.href).pathname;
      if(!path.startsWith('/api/local-control/'))return original(input,init);
      const body=init.body?JSON.parse(init.body):{};state.calls.push({path,...body});
      if(path.endsWith('/session'))return Response.json({connected:true});
      if(path.endsWith('/projects'))return Response.json({data:[]});
      if(path.endsWith('/codex-metrics'))return state.denied?Response.json({error:'PRIVATE SERVER MESSAGE'},{status:403}):Response.json(state.feed);
      if(path.endsWith('/codex-agent')&&body.action==='close')return Response.json({});
      throw Error('Unexpected request: '+path);
    };
  })()`});
  const general="document.querySelector('[data-codex-metrics-view=general]')";
  const kpis=`[...${general}.querySelectorAll('.metrics-kpi > strong')].map(el=>el.textContent)`;
  async function select(id,value){await evaluate(`(() => {const el=document.querySelector('#${id}');el.value=${JSON.stringify(value)};el.dispatchEvent(new Event('change',{bubbles:true}));})()`);}
  try {
    await navigate('/metrics');
    await waitFor("!!document.querySelector('[data-metrics-source=codex-agent] #codex-metrics-project')");
    assert.equal(await evaluate(`${general}.querySelector('.metrics-kpi > strong').textContent`),'4');
    assert.equal((await evaluate(kpis)).at(-1),'1');
    assert.equal(await evaluate("document.querySelector('.metrics-workspace').textContent.includes('Safe Cache Hit Rate')"),false);
    assert.equal(await evaluate("window.__codexDashboard.calls.some(c=>c.path.includes('/agent/comparisons')||['start','send'].includes(c.action))"),false);
    await select('codex-metrics-project','alpha');
    await waitFor(`${general}.querySelector('.metrics-kpi > strong').textContent==='2'`);
    assert.deepEqual((await evaluate(kpis)).slice(0,4),['2','6 / 4','2','33,3%']);
    const inputTokens=await evaluate(`${general}.querySelector('[data-comparison-metric=inputTokens]').textContent`);
    assert.ok(inputTokens.includes('125'));assert.ok(!inputTokens.includes('225'));
    assert.equal(await evaluate(`${general}.querySelector('.codex-metrics-differences dd').textContent`),'2');
    await select('codex-metrics-model','fixture-model');
    await select('codex-metrics-session',feed.sessions[0].id);
    await click('.codex-run-table button');
    assert.equal(await evaluate(`${general}.querySelector('.codex-run-details h2').textContent.includes('Bước 2')`),true);
    for(const [width,height] of [[1440,1000],[390,844]]){
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768});
      assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
      await evaluate('scrollTo(0,0)');await screenshot(`codex-dashboard-${width}.png`);
      await evaluate(`${general}.querySelector('.metrics-comparison').scrollIntoView({block:'start'})`);
      await screenshot(`codex-dashboard-comparison-${width}.png`);
    }
    await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    await evaluate("[...document.querySelectorAll('.codex-metrics-actions button')].find(b=>b.textContent==='Xuất JSON').click()");
    const exported=JSON.parse(await evaluate('window.__codexDashboard.blob.text()'));
    assert.equal(exported.scope.project,'alpha');assert.equal(exported.scope.model,'fixture-model');assert.equal(exported.rows.length,2);
    assert.ok(!JSON.stringify(exported).includes('PRIVATE'));
    await evaluate("[...document.querySelectorAll('.codex-metrics-actions button')].find(b=>b.textContent==='Xuất CSV').click()");
    assert.ok((await evaluate('window.__codexDashboard.blob.text()')).includes('"providerCachedTokens"'));
    await click('[role=tablist][aria-label="Phạm vi số liệu Codex"] button:nth-child(2)');
    await waitFor("!document.querySelector('[data-codex-metrics-view=off]').closest('[role=tabpanel]').hidden");
    assert.equal(await evaluate("document.querySelector('[data-codex-metrics-view=off] .metrics-kpi:nth-child(2) > strong').textContent"),'6');
    await click('[role=tablist][aria-label="Phạm vi số liệu Codex"] button:nth-child(3)');
    assert.equal(await evaluate("document.querySelector('[data-codex-metrics-view=verified] .metrics-kpi:nth-child(2) > strong').textContent"),'4');
    await click('[role=tablist][aria-label="Phạm vi số liệu Codex"] button:nth-child(1)');
    await evaluate("window.__codexDashboard.denied=true;document.querySelector('.codex-metrics-actions button').click()");
    await waitFor("!!document.querySelector('.codex-metrics [role=alert]') && !document.querySelector('.codex-metrics .metrics-kpis')");
    assert.equal(await evaluate("document.querySelector('.codex-metrics').textContent.includes('PRIVATE')"),false);
    await evaluate("window.__codexDashboard.denied=false;window.__codexDashboard.feed.sessions=[];document.querySelector('.codex-metrics-actions button').click()");
    await waitFor("!!document.querySelector('.codex-metrics-empty')");
    assert.deepEqual((await evaluate(kpis)).slice(0,4),['0','— / —','—','—']);
    assert.equal(await evaluate("window.__codexDashboard.calls.some(c=>['start','send'].includes(c.action))"),false);
    console.log('Đạt: dashboard Codex từ numeric trace, repo/phiên/model, ba tab, token delta/coverage, lỗi/empty, JSON/CSV và desktop/mobile; API fixtures.');
  } finally {await cdp('Page.removeScriptToEvaluateOnNewDocument',{identifier:script.identifier});}
}
