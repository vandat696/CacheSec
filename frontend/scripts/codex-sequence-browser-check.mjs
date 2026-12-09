import assert from "node:assert/strict";
import { createHash } from "node:crypto";

// Browser/source/trace fixtures only. Never calls a model or mutates project files.
export async function checkCodexSequence({cdp,navigate,evaluate,waitFor,click,fill,screenshot}) {
  const id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
  const repository={tenant_id:id,repo_id:id,repository_identity:"sequence-fixture",authority_epoch:1};
  const baseline={snapshot_id:id,repository_identity:repository.repository_identity,
    source_profile_digest:"sha256:"+"a".repeat(64),manifest_digest:"sha256:"+"b".repeat(64),files:[]};
  const versions={};
  for(const branch of ["off","verified"])for(const step of [1,2]) {
    const content=`${branch} P1\n${step===2?`${branch} P2\n`:""}`;
    const digest="sha256:"+createHash("sha256").update(content).digest("hex");
    versions[`${branch}-${step}`]={content:Buffer.from(content).toString("base64"),
      snapshot:{...baseline,snapshot_id:`bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb${step}`,
        manifest_digest:digest,files:[{file_id:id,path:"src/main.py",digest,byte_size:Buffer.byteLength(content)}]}};
  }
  const script=await cdp("Page.addScriptToEvaluateOnNewDocument",{source:`(() => {
    const original=window.fetch.bind(window),id=${JSON.stringify(id)},repository=${JSON.stringify(repository)},
      baseline=${JSON.stringify(baseline)},versions=${JSON.stringify(versions)};
    const state=window.__sequence={calls:[],step:0,session:null};
    const envelope=data=>({data,meta:{contract_version:'v0.2',identity_mode:'fixture',request_id:id}});
    const event=(kind,data)=>({kind,data,at:Date.now()/1000});
    window.fetch=async(input,init={})=>{
      const path=new URL(typeof input==='string'?input:input.url,location.href).pathname;
      if(!path.startsWith('/api/local-control/'))return original(input,init);
      const body=init.body?JSON.parse(init.body):{};state.calls.push({path,...body});
      if(path.endsWith('/session'))return Response.json({connected:true});
      if(path.endsWith('/codex-metrics'))return Response.json({version:1,limit:30,sessions:[]});
      if(path.endsWith('/codex-history'))return Response.json({items:[],projects:[],total:0,offset:0,limit:30});
      if(path.endsWith('/projects')){
        if(body.action==='list')return Response.json(envelope([{id:'empty',name:'Empty'}]));
        if(body.action==='open')return Response.json(envelope({project_id:'empty',repository,snapshot:baseline}));
        if(body.action==='sequence_snapshot')return Response.json(envelope({project_id:'empty',repository,
          snapshot:state.step?versions[body.branch+'-'+state.step].snapshot:baseline,
          sequence:{id:body.sequenceId,branch:body.branch},location:'empty/.cachesec/experiments/'+body.sequenceId+'/'+body.branch}));
        if(body.action==='sequence_read')return Response.json(envelope({snapshot_id:body.snapshotId,
          file_id:body.fileId,encoding:'base64',content:versions[body.branch+'-'+state.step].content}));
        throw Error('Unexpected baseline mutation');
      }
      if(path.endsWith('/codex-agent')){
        if(body.action==='list')return Response.json([]);
        if(body.action==='start')state.session={id:body.id,sequenceId:body.id,projectId:'empty',snapshotId:id,
          cacheMode:'compare',status:'ready',createdAt:1,events:[event('sequence_started',{sequence_id:body.id,project_id:'empty'})]};
        if(body.action==='send'){
          state.step++;const run='step-'+state.step;
          const events=[...state.session.events,event('comparison_start',{run_id:run,sequence_step:state.step,
            comparison_kind:'prompt-sequence',model:'fixture-model'})];
          for(const branch of ['off','verified'])events.push(event('branch_start',{run_id:run,branch}),
            event('user',{run_id:run,branch,text:body.prompt}),
            event('workspace_saved',{run_id:run,branch,project_id:'empty',sequence_id:body.id,
              path:'src/main.py',manifest_digest:versions[branch+'-'+state.step].snapshot.manifest_digest}),
            event('message',{run_id:run,branch,id:run+branch,text:branch+' finished '+state.step}),
            event('branch_summary',{run_id:run,branch,status:'completed'}));
          events.push(event('comparison_summary',{run_id:run,comparison_kind:'prompt-sequence',
            sequence_initial_conditions_match:true,step_starting_states_match:state.step===1,
            step_duration_ms:200,status:'completed',branches:['off','verified'].map(branch=>({branch,status:'completed',
              model_requests:2,inference_bypassed:0,admitted:0,duration_ms:100,usage:{inputTokens:10,outputTokens:2}}))}));
          state.session={...state.session,events,status:'ready'};
        }
        if(body.action==='close')return Response.json({});
        return Response.json(state.session);
      }
      return Response.json({},{status:503});
    };
  })()`});
  try {
    await navigate("/workspace");
    await waitFor("!!document.querySelector('.repository-start .repository-picker-list button')");
    await click('.repository-start .repository-picker-list button');
    await waitFor("document.querySelector('.repository-panel')?.dataset.connected==='true'");
    await evaluate("[...document.querySelectorAll('.repository-workspace-toolbar button')].find(b=>b.textContent==='Tệp mới').click()");
    await fill('dialog[open] input[aria-label="Đường dẫn tệp mới"]','unsaved.py');
    await click('dialog[open] button[type=submit]');
    // Moving to Metrics keeps the same mounted editor and its unsaved buffer.
    await click('.sidebar a[href="/metrics"]');
    await waitFor("location.pathname==='/metrics' && !!document.querySelector('.codex-metrics-empty')");
    assert.equal(await evaluate("!!document.querySelector('dialog[open] #unsaved-title')"),false);
    await click('.sidebar a[href="/workspace"]');
    await waitFor("location.pathname==='/workspace' && document.querySelector('.repository-save-status')?.textContent.includes('chưa lưu')");
    assert.equal(await evaluate("window.__sequence.calls.some(c=>c.action==='write')"),false);
    await fill('.codex-agent textarea','P1: tạo file');
    await click('.codex-agent button[type=submit]');
    await waitFor("!!document.querySelector('dialog[open] #unsaved-title')");
    assert.equal(await evaluate("window.__sequence.calls.some(c=>c.action==='start')"),false);
    await evaluate("[...document.querySelectorAll('dialog[open] button')].find(b=>b.textContent==='Hủy').click()");
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),'P1: tạo file');
    await click('.codex-agent button[type=submit]');
    await waitFor("!!document.querySelector('dialog[open] #unsaved-title')");
    await evaluate("[...document.querySelectorAll('dialog[open] button')].find(b=>b.textContent==='Không lưu').click()");
    await waitFor("document.querySelector('.sequence-workspace[data-branch=off] .cm-content')?.textContent.includes('off P1')");
    assert.equal(await evaluate("document.querySelector('.sequence-workspace .cm-content').contentEditable"),"false");
    assert.equal(await evaluate("!!document.querySelector('.sequence-workspace .repository-explorer')"),true);
    await click('.sequence-workspace .repository-explorer button');
    assert.equal(await evaluate("document.querySelector('.sequence-workspace .cm-content')?.textContent.includes('off P1')"),true);
    await click('.codex-branch-tabs button:nth-child(2)');
    await waitFor("document.querySelector('.sequence-workspace[data-branch=verified] .cm-content')?.textContent.includes('verified P1')");
    assert.equal(await evaluate("document.querySelector('.sequence-workspace .cm-content').textContent.includes('off P1')"),false);
    await fill('.codex-agent textarea','P2: tiếp tục');
    await click('.codex-agent button[type=submit]');
    await waitFor("document.querySelector('.sequence-workspace .cm-content')?.textContent.includes('verified P2')");
    assert.equal(await evaluate("document.querySelector('.sequence-workspace .cm-content').textContent.includes('verified P1')"),true);
    assert.equal(await evaluate("document.querySelectorAll('.codex-comparison-branch details').length"),2);
    await click('.codex-branch-tabs button:nth-child(1)');
    await waitFor("document.querySelector('.sequence-workspace .cm-content')?.textContent.includes('off P2')");
    assert.equal(await evaluate("window.__sequence.calls.filter(c=>c.action==='start').length"),1);
    assert.deepEqual(await evaluate("window.__sequence.calls.filter(c=>c.action==='send').map(c=>c.prompt)"),['P1: tạo file','P2: tiếp tục']);
    assert.equal(await evaluate("window.__sequence.calls.some(c=>c.action==='write')"),false);
    await evaluate("(() => {const el=document.querySelector('select[aria-label=\"Lượt so sánh Codex\"]');el.value='sequence-total';el.dispatchEvent(new Event('change',{bubbles:true}));})()");
    await waitFor("document.querySelector('.codex-cache-summary')?.textContent.includes('Toàn chuỗi · 2 bước')");
    assert.equal(await evaluate("document.querySelectorAll('.codex-comparison-branch').length"),2);
    assert.equal(await evaluate("document.querySelector('.codex-comparison-branch[data-branch=off] .codex-comparison-answer').textContent"),'off finished 2');
    assert.equal(await evaluate("document.querySelector('.codex-comparison-branch[data-branch=verified] .codex-comparison-answer').textContent"),'verified finished 2');
    assert.equal(await evaluate("document.querySelector('.codex-comparison-request > span').textContent"),'Prompt gần nhất');
    const rows=await evaluate("[...document.querySelectorAll('.codex-cache-table tbody tr')].map(row=>[...row.cells].map(cell=>cell.textContent))");
    assert.deepEqual(rows.find(row=>row[0]==='Request model').slice(1),['4','4']);
    for(const [width,height] of [[1440,900],[390,844]]) {
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768});
      assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
      await evaluate("document.querySelector('.sequence-workspace').scrollIntoView({block:'start'})");
      await screenshot(`codex-sequence-${width}.png`);
    }
    await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:900,deviceScaleFactor:1,mobile:false});
    await fill('.codex-agent textarea','P3 draft chưa gửi');
    const closedBefore=await evaluate("window.__sequence.calls.filter(c=>c.action==='close').length");
    await click('.sidebar a[href="/metrics"]');
    await waitFor("location.pathname==='/metrics' && !!document.querySelector('.codex-metrics-empty')");
    assert.equal(await evaluate("window.__sequence.calls.filter(c=>c.action==='close').length"),closedBefore);
    await click('.sidebar a[href="/workspace"]');
    await waitFor("location.pathname==='/workspace' && document.querySelector('.sequence-workspace .cm-content')?.textContent.includes('off P2')");
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),'P3 draft chưa gửi');
    assert.equal(await evaluate("window.__sequence.calls.filter(c=>c.action==='start').length"),1);
    // A quota failure ends the turn, keeps the next draft and source, and exposes recovery controls.
    await evaluate(`(() => {
      const state=window.__sequence,at=Date.now()/1000;
      state.session={...state.session,status:'ready',events:[...state.session.events,
        {kind:'comparison_start',at,data:{run_id:'quota-run',comparison_kind:'prompt-sequence'}},
        {kind:'model_request',at,data:{run_id:'quota-run',branch:'off',http_status:429,provider_error:'CODEX_QUOTA_EXCEEDED'}},
        {kind:'error',at,data:{run_id:'quota-run',branch:'off',code:'CODEX_QUOTA_EXCEEDED'}},
        {kind:'comparison_summary',at,data:{run_id:'quota-run',comparison_kind:'prompt-sequence',status:'failed',branches:[]}}
      ]};
    })()`);
    await waitFor("document.querySelector('.codex-agent .codex-state')?.textContent==='Giới hạn sử dụng'");
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),'P3 draft chưa gửi');
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').disabled"),false);
    assert.equal(await evaluate("document.querySelector('.codex-agent button[type=submit]').disabled"),true);
    assert.equal(await evaluate("[...document.querySelectorAll('.codex-agent > header button')].find(b=>b.textContent==='Phiên mới').disabled"),false);
    assert.equal(await evaluate("document.querySelector('.codex-agent .dev-messages').textContent.includes('Codex đang xử lý')"),false);
    assert.ok(await evaluate("document.querySelector('.sequence-workspace .cm-content').textContent.includes('off P2')"));
    assert.equal(await evaluate("window.__sequence.calls.filter(c=>c.action==='send').length"),2);
    await screenshot('codex-sequence-quota.png');
    console.log('Đạt: repo trống, một phiên/hai prompt, file mới tự hiện, đổi nhánh đúng source, readonly và tổng cả chuỗi; API fixtures.');
  } finally {await cdp('Page.removeScriptToEvaluateOnNewDocument',{identifier:script.identifier});}
}
