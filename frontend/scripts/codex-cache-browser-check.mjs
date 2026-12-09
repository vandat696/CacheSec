import assert from "node:assert/strict";

// Trace/session/source fixtures only. Never starts Codex, sends prompts or writes files.
export async function checkCodexCacheMetrics({cdp, navigate, evaluate, waitFor, click, screenshot}) {
  const id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
  const event = (kind, data) => ({kind, data, at: 1});
  const timings = {verification_ms: 120, lookup_ms: 2, upstream_ms: 300, tool_ms: 20};
  const events = [
    event("comparison_start", {run_id:"one", model:"fixture-model"}),
    event("branch_start", {branch:"off"}),
    event("user", {run_id:"one",branch:"off",text:"Một prompt chung"}),
    event("message", {run_id:"one",branch:"off",id:"same",text:"Phản hồi không cache lượt 1\n\nĐã đọc cấu trúc project và tạo bản sửa cho main.py.\n\n• Giữ nguyên API hiện có.\n• Thêm kiểm tra đầu vào.\n\nChưa chạy test."}),
    event("local_change", {run_id:"one",branch:"off",path:"main.py",content:"off draft one"}),
    event("branch_summary", {branch:"off",status:"completed"}),
    event("branch_start", {branch:"verified"}),
    event("user", {run_id:"one",branch:"verified",text:"Một prompt chung"}),
    event("message", {run_id:"one",branch:"verified",id:"same",text:"Phản hồi có cache lượt 1\n\nĐã tạo bản sửa cho main.py. Lượt này có thao tác bị chặn do source thay đổi.\n\nCần kiểm tra lại source trước khi tiếp tục. Chưa chạy test."}),
    event("local_change", {run_id:"one",branch:"verified",path:"main.py",content:"cache draft one"}),
    event("model_request", {run_id:"one", branch:"verified", decision_id: "decision-a", source: "cache", cache_outcome: "hit",
      cache_reason: "exact_verified", http_status: 200, duration_ms: 122, timings_ms: {...timings, upstream_ms: 0}}),
    event("decision_tool_result", {run_id:"one", branch:"verified", decision_id: "decision-a", call_id: "call-a", source: "cache", success: false}),
    event("model_request", {run_id:"one", branch:"verified", decision_id: "decision-b", source: "none", cache_outcome: "rejected",
      cache_reason: "source_changed", http_status: 503, duration_ms: 30,
      timings_ms: {verification_ms: 30, lookup_ms: 0, upstream_ms: 0}}),
    event("branch_summary", {branch:"verified",status:"failed"}),
    event("comparison_summary", {run_id:"one", status: "failed", initial_conditions_match: true, branches: [
      {branch: "off", status: "completed", model_requests: 3, inference_bypassed: 0, admitted: 0,
        duration_ms: 900, usage: null, test_status: null},
      {branch: "verified", status: "failed", model_requests: 2, inference_bypassed: 1, admitted: 0,
        cached_tools_succeeded: 0, cached_tools_failed: 1, cache_entries_at_start: 5,
        cache_reasons: {exact_verified: 1, source_changed: 1}, timings_ms: timings,
        duration_ms: 1000, usage: {inputTokens: 100, outputTokens: 20, cachedInputTokens: 60}, test_status: null}]}),
  ];
  events.push(event("comparison_start", {run_id:"two",model:"fixture-model"}),
    event("message", {run_id:"two",branch:"off",id:"same",text:"Phản hồi không cache lượt 2"}),
    event("message", {run_id:"two",branch:"verified",id:"same",text:"Phản hồi có cache lượt 2"}),
    event("comparison_summary", {run_id:"two",status:"completed",initial_conditions_match:null,branches:[]}));
  const script = await cdp("Page.addScriptToEvaluateOnNewDocument", {source: `(() => {
    const original = window.fetch.bind(window);
    const id=${JSON.stringify(id)}, events=${JSON.stringify(events)};
    window.__codexUiActions=[];
    const envelope=data=>({data,meta:{contract_version:'v0.2',identity_mode:'fixture',request_id:id}});
    window.fetch=async(input,init={})=>{
      const path=new URL(typeof input==='string'?input:input.url,location.href).pathname;
      if(!path.startsWith('/api/local-control/'))return original(input,init);
      if(path.endsWith('/session'))return Response.json({connected:true});
      if(path.endsWith('/codex-history'))return Response.json({items:[],projects:[],total:0,offset:0,limit:30});
      if(path.endsWith('/projects')){
        const body=JSON.parse(init.body);
        if(body.action==='list')return Response.json(envelope([{id:'fixture-repo',name:'Fixture repo'}]));
        if(body.action==='open')return Response.json(envelope({project_id:body.projectId,
          repository:{tenant_id:id,repo_id:id,repository_identity:'fixture',authority_epoch:1},
          snapshot:{snapshot_id:id,repository_identity:'fixture',source_profile_digest:'sha256:'+'a'.repeat(64),
            manifest_digest:'sha256:'+'b'.repeat(64),files:[]}}));
        throw Error('Unexpected project mutation');
      }
      if(path.endsWith('/repository'))return Response.json(envelope({tenant_id:id,repo_id:id,repository_identity:'fixture',authority_epoch:1}));
      if(path.endsWith('/repository/snapshots'))return Response.json(envelope({snapshot_id:id,repository_identity:'fixture',
        source_profile_digest:'sha256:'+'a'.repeat(64),manifest_digest:'sha256:'+'b'.repeat(64),
        files:[{file_id:id,path:'main.py',digest:'sha256:'+'c'.repeat(64),byte_size:0}]}));
      if(path.endsWith('/codex-agent')){
        const body=JSON.parse(init.body);
        window.__codexUiActions.push(body.action);
        if(body.action==='list')return Response.json([{id,snapshotId:id,createdAt:1}]);
        if(body.action==='read')return Response.json({id,snapshotId:id,projectId:'fixture-repo',cacheMode:'compare',status:'closed',events,createdAt:1});
        if(body.action==='close')return Response.json({});
        throw Error('This browser check cannot start/send Codex');
      }
      return Response.json({}, {status:503});
    };
  })()`});
  try {
    await navigate("/workspace");
    await waitFor("!!document.querySelector('.repository-start .repository-picker-list button')");
    await click('.repository-start .repository-picker-list button');
    await waitFor("!!document.querySelector('.codex-cache-summary')");
    assert.equal(await evaluate("!!document.querySelector('.codex-agent .codex-cache-summary')"),false);
    assert.equal(await evaluate("document.querySelector('#workspace-codex-comparison').closest('.dev-workbench')===null"),true);
    assert.equal(await evaluate("document.querySelectorAll('.codex-agent textarea').length"),1);
    assert.equal(await evaluate("document.querySelector('.codex-agent [role=tabpanel]').textContent.includes('Phản hồi có cache')"),false);
    assert.equal(await evaluate("document.querySelector('#workspace-codex-comparison').textContent.includes('Chưa xác minh')"),true);
    await evaluate("(() => {const el=document.querySelector('select[aria-label=\"Lượt so sánh Codex\"]');el.value='one';el.dispatchEvent(new Event('change',{bubbles:true}));})()");
    await waitFor("document.querySelector('#workspace-codex-comparison').textContent.includes('Phản hồi không cache lượt 1')");
    assert.equal(await evaluate("document.querySelector('#workspace-codex-comparison').textContent.includes('Phản hồi không cache lượt 2')"),false);
    assert.equal(await evaluate("document.querySelector('.codex-comparison-branch[data-branch=off] .codex-comparison-answer').textContent.includes('Phản hồi có cache')"),false);
    assert.equal(await evaluate("document.querySelector('.codex-comparison-branch[data-branch=verified] .codex-comparison-answer').textContent.includes('Phản hồi không cache')"),false);
    await click('.codex-branch-tabs button:nth-child(2)');
    assert.equal(await evaluate("document.querySelector('.codex-agent [role=tabpanel]').textContent.includes('Phản hồi có cache lượt 1')"),true);
    assert.equal(await evaluate("document.querySelector('.codex-agent [role=tabpanel]').textContent.includes('Phản hồi không cache')"),false);
    assert.equal(await evaluate("window.__codexUiActions.some(action=>['start','send'].includes(action))"),false);
    const rows = await evaluate("[...document.querySelectorAll('.codex-cache-summary > .codex-cache-table tbody tr')].map(row=>[...row.cells].map(cell=>cell.textContent))");
    assert.deepEqual(rows.find(row => row[0] === "Tool từ cache · xong / lỗi").slice(1), ["— / —", "0 / 1"]);
    assert.equal(await evaluate("[...document.querySelectorAll('.codex-tool summary')].some(el=>el.textContent.includes('Tool lỗi / bị chặn'))"), true);
    await click('.codex-cache-summary > details > summary');
    assert.equal(await evaluate("document.querySelector('.codex-cache-summary details').textContent.includes('Token cache phía provider')"), true);
    await evaluate("document.querySelectorAll('.codex-tool').forEach(el=>el.open=true)");
    assert.equal(await evaluate("document.querySelector('.codex-agent').textContent.includes('Source đã đổi')"), true);
    for (const [width,height] of [[1440,900],[390,844]]) {
      await cdp("Emulation.setDeviceMetricsOverride", {width,height,deviceScaleFactor:1,mobile:width<768});
      assert.equal(await evaluate("document.documentElement.scrollWidth<=innerWidth"), true);
      const columns=await evaluate("[...document.querySelectorAll('.codex-comparison-branch')].map(el=>{const r=el.getBoundingClientRect();return {left:r.left,top:r.top,bottom:r.bottom,width:r.width,height:r.height};})");
      assert.equal(columns.length,2);
      if(width>=768) {
        assert.ok(Math.abs(columns[0].top-columns[1].top)<1);
        assert.ok(Math.abs(columns[0].width-columns[1].width)<1);
        assert.ok(Math.abs(columns[0].height-columns[1].height)<1);
        assert.ok(columns[1].left>columns[0].left+columns[0].width);
      } else assert.ok(columns[1].top>=columns[0].bottom);
      await evaluate("document.querySelector('#workspace-codex-comparison').scrollIntoView({block:'start'})");
      await screenshot(`codex-comparison-columns-${width}.png`);
      await evaluate("document.querySelector('.codex-agent').scrollIntoView({block:'start'})");
      if(width<768)assert.ok(await evaluate("document.querySelector('.codex-agent .dev-messages').clientHeight>=120"));
      await screenshot(`codex-tabs-${width}.png`);
      await evaluate("document.querySelector('.codex-cache-summary').scrollIntoView({block:'end'})");
      await screenshot(`codex-cache-metrics-${width}.png`);
    }
    console.log("Đạt: hai tab/ô nhập chung, đổi tab không chạy model, kết quả theo lượt bên dưới Workspace, cache/tool/timing và desktop/mobile; API fixtures.");
  } finally {await cdp("Page.removeScriptToEvaluateOnNewDocument", {identifier:script.identifier});}
}
