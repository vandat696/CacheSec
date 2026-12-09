import { projectCodexMetrics } from "../src/features/metrics/codex/codexMetricsProjection.ts";

export const metricsSessionId="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const event=(kind,data,at=10)=>({kind,data,at});
export function metricsSession({id=metricsSessionId,projectId="alpha",createdAt=1000,failed=false,missing=false}={}) {
  const events=[event("ready",{model:"fixture-model",cli_version:"0.164.0",private:"must-not-export"}),
    event("sequence_started",{sequence_id:id})];
  const steps=missing||failed?1:2;
  for(let step=1;step<=steps;step++) {
    const run_id=`run-${step}`;
    events.push(event("comparison_start",{run_id,model:"fixture-model",comparison_kind:"prompt-sequence"},step*10));
    const branches=[];
    for(const branch of ["off","verified"]) {
      if(failed && branch==="verified")continue;
      events.push(event("branch_start",{run_id,branch}),event("user",{run_id,branch,text:"PRIVATE PROMPT"}));
      const count=branch==="off"?3:2;
      if(!missing) for(let index=0;index<3;index++)events.push(event("model_request",{run_id,branch,
        decision_id:`${step}-${branch}-${index}`,model_dispatched:branch==="off"||index>0,
        cache_outcome:branch==="off"?"off":index===0?"hit":"miss",cache_reason:branch==="off"?"cache_disabled":index===0?"exact_verified":"no_exact_entry"}));
      events.push(event("tool_end",{run_id,branch,call_id:"same-id",success:true,result:{content:"PRIVATE SOURCE"}}),
        event("workspace_saved",{run_id,branch,path:"private/path.py"}),
        event("message",{run_id,branch,text:"PRIVATE ANSWER"}));
      const summary={branch,status:failed?"failed":"completed",
        model_requests:count,request_attempts:3,inference_bypassed:branch==="off"?0:1,admitted:branch==="off"?0:1,
        duration_ms:branch==="off"?1000:800,usage:{inputTokens:step===1?100:25,outputTokens:10,cachedInputTokens:20},
        cached_tools_succeeded:branch==="off"?0:1,cached_tools_failed:0,
        cache_reasons:{[branch==="off"?"cache_disabled":"exact_verified"]:1},
        timings_ms:{verification_ms:12,fingerprint_ms:2,lookup_ms:1,upstream_ms:600,tool_ms:50},test_status:null};
      if(missing){delete summary.model_requests;delete summary.usage;delete summary.cached_tools_succeeded;}
      branches.push(summary);events.push(event("branch_summary",{run_id,...summary}));
    }
    events.push(event("comparison_summary",{run_id,comparison_kind:"prompt-sequence",sequence_step:step,
      status:failed?"failed":"completed",sequence_initial_conditions_match:true,step_starting_states_match:step===1,branches}));
  }
  return {id,projectId,snapshotId:id,sequenceId:id,createdAt,status:"closed",cacheMode:"compare",events};
}
export function metricsFeed() {
  return {version:1,limit:30,sessions:[projectCodexMetrics(metricsSession()),
    projectCodexMetrics(metricsSession({id:"bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",projectId:"beta",createdAt:2000,missing:true}))]};
}
