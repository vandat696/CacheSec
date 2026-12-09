import assert from "node:assert/strict";
import { createHash } from "node:crypto";

// API/source/Codex fixtures only. No live backend, model requests or project writes.
export async function checkWorkspaceStart({cdp, navigate, evaluate, waitFor, click, fill, screenshot}) {
  const id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
  const content = "print('repo-selection-fixture')\n";
  const repository = {tenant_id:id, repo_id:id, repository_identity:"selection-fixture", authority_epoch:1};
  const snapshot = {snapshot_id:id, repository_identity:repository.repository_identity,
    source_profile_digest:"sha256:"+"a".repeat(64), manifest_digest:"sha256:"+"b".repeat(64),
    files:[{file_id:id, path:"main.py", byte_size:Buffer.byteLength(content),
      digest:"sha256:"+createHash("sha256").update(content).digest("hex")}]};
  const script = await cdp("Page.addScriptToEvaluateOnNewDocument", {source:`(() => {
    const original=window.fetch.bind(window), id=${JSON.stringify(id)};
    const repository=${JSON.stringify(repository)}, snapshot=${JSON.stringify(snapshot)};
    const state=window.__workspaceStart={calls:[], denied:new URLSearchParams(location.search).has('denied'), empty:false,
      codex:null, ready:false, failStart:false, failReady:false, failSend:false,
      folders:[{id:'alpha',name:'Alpha'},{id:'beta',name:'Beta'},{id:'quotation',name:'Quotation'}]};
    const envelope=data=>({data,meta:{contract_version:'v0.2',identity_mode:'fixture',request_id:id}});
    window.fetch=async(input,init={})=>{
      const url=new URL(typeof input==='string'?input:input.url,location.href), path=url.pathname;
      if(url.origin!==location.origin || !path.startsWith('/api/local-control/'))return original(input,init);
      const body=init.body?JSON.parse(init.body):{};
      state.calls.push({path,...body});
      if(path.endsWith('/session'))return Response.json({connected:true});
      if(path.endsWith('/codex-history'))return Response.json({items:[],projects:[],total:0,offset:0,limit:30});
      if(path.endsWith('/projects')){
        if(body.action==='list')return state.denied?Response.json({error:'denied'},{status:403}):
          Response.json(envelope(state.empty?[]:state.folders));
        if(body.action==='create'){
          if(state.folders.some(folder=>folder.id.toLowerCase()===body.projectId.toLowerCase()))return Response.json({error:'PROJECT_ALREADY_EXISTS'},{status:409});
          const folder={id:body.projectId,name:body.projectId};state.folders.push(folder);
          return Response.json(envelope(folder));
        }
        if(body.action==='open')return Response.json(envelope({project_id:body.projectId,repository,
          snapshot:{...snapshot,snapshot_id:body.projectId==='beta'?'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb':id,
          files:['alpha','beta','quotation'].includes(body.projectId)?snapshot.files:[]}}));
        if(body.action==='read')return Response.json(envelope({snapshot_id:body.snapshotId,file_id:id,encoding:'base64',content:${JSON.stringify(Buffer.from(content).toString('base64'))}}));
        throw Error('Unexpected project mutation');
      }
      if(path.endsWith('/repository'))return Response.json(envelope(repository));
      if(path.endsWith('/repository/snapshots'))return Response.json(envelope(snapshot));
      if(path.endsWith('/codex-agent')){
        if(body.action==='list')return Response.json([]);
        if(body.action==='start'){
          if(state.failStart)return Response.json({error:'CODEX_START_FAILED'},{status:503});
          state.codex={id:body.id,snapshotId:body.snapshotId,projectId:body.projectId,cacheMode:body.cacheMode,
            status:'starting',events:[],createdAt:1};
        }else if(body.action==='read' && state.codex.status==='starting'){
          state.codex={...state.codex,status:state.failReady?'error':state.ready?'ready':'starting',
            events:state.failReady?[{kind:'error',data:{code:'CODEX_START_FAILED'},at:1}]:[]};
        }else if(body.action==='send'){
          if(state.failSend)return Response.json({error:'CODEX_COMMAND_FAILED'},{status:503});
          state.codex={...state.codex,status:'ready'};
        }else if(body.action==='close'){
          if(state.codex?.id===body.id)state.codex={...state.codex,status:'closed'};
          return Response.json({...state.codex,id:body.id,status:'closed'});
        }
        return Response.json(state.codex);
      }
      return Response.json({}, {status:503});
    };
  })()`});
  const chooser = "document.querySelectorAll('.repository-start .repository-picker-list button').length === 3";
  const selected = "document.querySelector('.repository-panel')?.dataset.connected === 'true'";
  const calls = () => evaluate("window.__workspaceStart.calls");
  async function assertUnselected() {
    assert.equal(await evaluate(selected), false);
    assert.equal(await evaluate("document.querySelector('.repository-panel').dataset.sessionReady"), "true");
    assert.ok((await calls()).every(call => !call.path.includes('/repository') && !call.path.includes('/codex-agent') && !['open','read','write'].includes(call.action)));
    assert.equal(await evaluate("document.querySelector('.codex-agent header button')?.disabled"), true);
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea')?.disabled"), true);
  }
  try {
    await navigate("/workspace");
    await waitFor(chooser);
    await assertUnselected();
    await click('.repository-start [data-action=create-project]');
    await fill('.repository-start input[aria-label="Tên repo mới"]','../outside');
    await evaluate("document.querySelector('.repository-start .repository-create-form').requestSubmit()");
    await waitFor("!!document.querySelector('.repository-create-form [role=alert]')");
    assert.equal((await calls()).filter(call=>call.action==='create').length,0);
    await fill('.repository-start input[aria-label="Tên repo mới"]','Alpha');
    await evaluate("document.querySelector('.repository-start .repository-create-form').requestSubmit()");
    await waitFor("document.querySelector('.repository-create-form [role=alert]')?.textContent.includes('đã tồn tại')");
    assert.equal(await evaluate(selected),false);
    for(const [width,height] of [[1440,900],[390,844]]) {
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<768});
      await evaluate("document.querySelector('.repository-create-form').scrollIntoView({block:'center'})");
      assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
      await screenshot(`create-repo-${width}.png`);
    }
    await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:900,deviceScaleFactor:1,mobile:false});
    await click('.repository-create-form button[type=button]');
    for(const [width,height] of [[1440,900],[390,844]]) {
      await cdp("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile:width<768});
      assert.equal(await evaluate("document.documentElement.scrollWidth <= innerWidth"),true);
      await screenshot(`workspace-start-${width}.png`);
    }
    await cdp("Emulation.setDeviceMetricsOverride",{width:1440,height:900,deviceScaleFactor:1,mobile:false});
    await fill('.repository-start input', 'missing');
    await waitFor("document.querySelector('.repository-start').textContent.includes('Không tìm thấy repo.')");
    await fill('.repository-start input', 'Alpha');
    await waitFor("document.querySelectorAll('.repository-start .repository-picker-list button').length === 1");
    await click('.repository-start .repository-picker-list button');
    await waitFor(selected);
    await waitFor("document.querySelector('.cm-content')?.textContent.includes('repo-selection-fixture')");
    assert.deepEqual((await calls()).filter(call=>call.action==='open').map(call=>call.projectId),['alpha']);
    assert.ok((await calls()).every(call=>!call.path.includes('/repository') && !['start','send','write'].includes(call.action)));

    // First Send starts a session, waits for readiness, then dispatches exactly once.
    const prompt = 'Đọc cấu trúc repo này.';
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').disabled"), false);
    await fill('.codex-agent textarea', prompt);
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"), prompt);
    assert.equal(await evaluate("document.querySelector('.codex-agent button[type=submit]').disabled"), false);
    assert.ok((await calls()).every(call=>!['start','send'].includes(call.action)));
    await evaluate("document.querySelector('.codex-agent form').requestSubmit(); document.querySelector('.codex-agent form').requestSubmit()");
    await waitFor("window.__workspaceStart.calls.filter(call=>call.action==='start').length===1");
    assert.equal((await calls()).filter(call=>call.action==='send').length,0);
    assert.equal(await evaluate("document.querySelector('.codex-agent button[type=submit]').disabled"),true);
    const nextPrompt = prompt + ' Giữ bản nháp tiếp theo.';
    await fill('.codex-agent textarea', nextPrompt);
    await evaluate('window.__workspaceStart.ready=true');
    await waitFor("window.__workspaceStart.calls.some(call=>call.action==='send') && !document.querySelector('.codex-agent button[type=submit]').disabled");
    const first = (await calls()).find(call=>call.action==='send');
    const start = (await calls()).find(call=>call.action==='start');
    assert.equal(first.id,start.id);
    assert.equal(start.projectId,'alpha');
    assert.equal(start.cacheMode,'compare');
    assert.equal(first.prompt,prompt);
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),nextPrompt);
    await click('.codex-agent button[type=submit]');
    await waitFor("document.querySelector('.codex-agent textarea').value===''");
    assert.equal((await calls()).filter(call=>call.action==='start').length,1);
    assert.equal((await calls()).filter(call=>call.action==='send').length,2);

    // Startup failure preserves the draft, dispatches no prompt and never retries itself.
    await fill('select[aria-label="Chế độ cache Codex"]','verified');
    await fill('.codex-agent textarea',prompt);
    await evaluate('window.__workspaceStart.failReady=true');
    await click('.codex-agent button[type=submit]');
    await waitFor("!!document.querySelector('.codex-agent [role=alert]') && !document.querySelector('.codex-agent button[type=submit]').disabled");
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),prompt);
    assert.equal((await calls()).filter(call=>call.action==='send').length,2);
    assert.equal((await calls()).filter(call=>call.action==='start').length,2);
    await evaluate('window.__workspaceStart.failReady=false');
    await evaluate('window.__workspaceStart.failStart=true');
    await click('.codex-agent button[type=submit]');
    await waitFor("!!document.querySelector('.codex-agent [role=alert]') && !document.querySelector('.codex-agent button[type=submit]').disabled");
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),prompt);
    assert.equal((await calls()).filter(call=>call.action==='send').length,2);
    await evaluate('window.__workspaceStart.failStart=false');
    await click('.codex-agent button[type=submit]');
    await waitFor("document.querySelector('.codex-agent textarea').value===''");
    assert.equal((await calls()).filter(call=>call.action==='start').at(-1).cacheMode,'verified');

    // A lost send ACK is retried only by the user, with the same session/key.
    await fill('.codex-agent textarea',prompt);
    await evaluate('window.__workspaceStart.failSend=true');
    await click('.codex-agent button[type=submit]');
    await waitFor("!!document.querySelector('.codex-agent [role=alert]') && !document.querySelector('.codex-agent button[type=submit]').disabled");
    const failedSend=(await calls()).filter(call=>call.action==='send').at(-1);
    await evaluate('window.__workspaceStart.failSend=false');
    await click('.codex-agent button[type=submit]');
    await waitFor("document.querySelector('.codex-agent textarea').value===''");
    const retry=(await calls()).filter(call=>call.action==='send').at(-1);
    assert.equal(retry.id,failedSend.id);
    assert.equal(retry.key,failedSend.key);

    // Changing repositories while startup is pending cancels the queued prompt.
    await fill('select[aria-label="Chế độ cache Codex"]','off');
    await fill('.codex-agent textarea',prompt);
    await evaluate('window.__workspaceStart.ready=false');
    await click('.codex-agent button[type=submit]');
    await waitFor("window.__workspaceStart.codex?.status==='starting'");
    const sendCount=(await calls()).filter(call=>call.action==='send').length;
    await click('.repository-file-menu > summary');
    await click('.repository-project-options button');
    await waitFor("document.querySelectorAll('dialog[open] .repository-picker-list button').length===3");
    await fill('dialog[open] input','Beta');
    await click('dialog[open] .repository-picker-list button');
    await waitFor("document.querySelector('.repository-project-menu strong')?.textContent==='beta'");
    await evaluate('window.__workspaceStart.ready=true; new Promise(resolve=>setTimeout(resolve,850))');
    assert.equal((await calls()).filter(call=>call.action==='send').length,sendCount);
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').value"),'');
    console.log('Đạt: Gửi mở phiên rồi chờ ready, chống gửi trùng, giữ draft khi lỗi, retry cùng key và hủy khi đổi repo; Codex fixture.');

    // Reload does not restore the previous repo or automatically open quotation.
    await navigate('/workspace');
    await waitFor(chooser);
    await assertUnselected();
    assert.equal(await evaluate("!!document.querySelector('#repository-start-control, #repository-open-control, .dev-quotation-link, a[href=\"/quotations\"], [data-workbench-view=quotations]')"),false);
    assert.equal((await calls()).filter(call=>call.path.endsWith('/repository/snapshots')).length,0);
    // The retired page redirects to the normal chooser without opening any repository.
    await navigate('/quotations');
    await waitFor("location.pathname==='/workspace' && !!document.querySelector('.repository-start')");
    await assertUnselected();

    // List failures stay visible and never substitute another repository.
    await navigate('/workspace?denied=1');
    await waitFor("!!document.querySelector('.repository-start [role=alert]')");
    await assertUnselected();
    await evaluate('window.__workspaceStart.denied=false; window.__workspaceStart.empty=true');
    await click('.repository-start [data-action=retry-projects]');
    await waitFor("document.querySelector('.repository-start').textContent.includes('Chưa có repo.')");
    await assertUnselected();

    // The File picker shares the same list and still opens the chosen source.
    await evaluate('window.__workspaceStart.empty=false');
    await click('.repository-file-menu > summary');
    await click('.repository-project-options button');
    await waitFor("document.querySelectorAll('dialog[open] .repository-picker-list button').length === 3");
    await fill('dialog[open] input','Beta');
    await waitFor("document.querySelectorAll('dialog[open] .repository-picker-list button').length === 1");
    await click('dialog[open] .repository-picker-list button');
    await waitFor(selected);
    assert.deepEqual((await calls()).filter(call=>call.action==='open').map(call=>call.projectId),['beta']);

    // Create and open an empty repo from the landing screen, with one dispatch on double submit.
    await navigate('/workspace');
    await waitFor(chooser);
    await click('.repository-start [data-action=create-project]');
    await fill('.repository-create-form input','new-web-repo');
    await evaluate("document.querySelector('.repository-create-form').requestSubmit();document.querySelector('.repository-create-form').requestSubmit()");
    await waitFor("document.querySelector('.repository-project-menu strong')?.textContent==='new-web-repo'");
    assert.equal((await calls()).filter(call=>call.action==='create').length,1);
    assert.equal((await calls()).filter(call=>call.action==='read').length,0);
    assert.equal(await evaluate("document.querySelector('.codex-agent textarea').disabled"),false);
    assert.ok((await calls()).every(call=>!['start','send','write'].includes(call.action)));

    // The same create action is also available in File/Open folder.
    await click('.repository-file-menu > summary');
    await click('.repository-project-options button');
    await waitFor("!!document.querySelector('dialog[open] [data-action=create-project]')");
    await click('dialog[open] [data-action=create-project]');
    await fill('dialog[open] .repository-create-form input','another-web-repo');
    await evaluate("document.querySelector('dialog[open] .repository-create-form').requestSubmit()");
    await waitFor("document.querySelector('.repository-project-menu strong')?.textContent==='another-web-repo'");
    assert.equal(await evaluate("!!document.querySelector('dialog[open]')"),false);
    console.log('Đạt: tạo repo ở màn chọn/menu File, chặn tên/path/trùng, double submit chỉ tạo một lần, mở repo rỗng và không tự gọi model; API fixture.');
  } finally {
    await cdp('Page.removeScriptToEvaluateOnNewDocument',{identifier:script.identifier});
  }
}
