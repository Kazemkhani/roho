// Add the completed training-only screen; preserve all historical evidence.
import {readFileSync, writeFileSync, existsSync, copyFileSync} from 'node:fs';
import {resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../..');
const read = p => readFileSync(resolve(root,p),'utf8');
const hash = p => createHash('sha256').update(readFileSync(resolve(root,p))).digest('hex');
const saved = resolve(here,'artifact-before-proposer-screen.json');
if (!existsSync(saved)) copyFileSync(resolve(here,'artifact.json'), saved);
const previous = JSON.parse(readFileSync(saved,'utf8'));
assert.equal(previous.manifest.blocks.length,49);
const a = structuredClone(previous);
const now = new Date().toISOString();
const fresh = JSON.parse(execFileSync('python3',['scripts/audit_proposer_screen.py','results/roho-proposer-screen-results.zip'],{cwd:root,encoding:'utf8'}));
assert.deepEqual(fresh,JSON.parse(read('results/proposer-screen-audit.json')));
assert.equal(fresh.audit,'passed_completed');
assert.equal(fresh.archive_sha256,'753fae6ac3bd1c1ac5d32da2d2558dc684834a9ec3e0d766d151c43fe933a15c');
assert.equal(hash('dist/roho-proposer-screen-source.zip'),fresh.source_sha256);
assert.equal(fresh.episodes_regraded,80);
assert.equal(fresh.completed_tokens,56901);
assert.equal(fresh.summary.development_or_test_opened,false);
assert.ok(fresh.summary.candidate_results.every(r=>!r.training_useful && r.reason==='training_regression'));
const prior = JSON.parse(execFileSync('python3',['-c','import json; from paper.build_evidence import evidence; print(json.dumps(evidence()))'],{cwd:root,encoding:'utf8'}));
assert.equal(prior.reduce((n,r)=>n+r.independently_regraded_episodes,0),340);
const testsRun = spawnSync('python3',['-m','unittest','discover','-s','tests','-q'],{cwd:root,encoding:'utf8'});
assert.equal(testsRun.status,0,testsRun.stderr);
const tests = Number(testsRun.stderr.match(/Ran (\d+) tests/)?.[1]);
assert.equal(tests,125);
const sql = read('reports/coauthor-executive/proposer_screen.sql');
const rows = JSON.parse(execFileSync('sqlite3',['-json',':memory:'],{cwd:root,encoding:'utf8',input:sql}));
assert.equal(rows.length,7);
assert.equal(rows[0].solved,6);
assert.equal(rows[1].status,'Abstained');
assert.equal(rows[1].solved,null);
for (const r of fresh.summary.candidate_results) {
  const row=rows.find(x=>x.label===`${r.configuration==='propose-small'?'S':'L'}${r.slot}`);
  assert.equal(row.solved,Math.round(r.training.success*r.training.n));
  assert.equal(row.mean_tokens,r.training.mean_tokens);
  assert.equal(row.lost,r.training_losses.lost);
  assert.equal(row.previously_solved,r.training_losses.previously_solved);
}
const block=id=>{const b=a.manifest.blocks.find(b=>b.id===id);assert.ok(b,id);return b;};
const set=(id,body,sourceId)=>{const b=block(id);b.body=body;delete b.sourceId;if(sourceId)b.sourceId=sourceId;};
function source(id,label,path,description,query={}) {
  const s={id,label,path,query:{engine:'Reviewed local ROHO artifacts',language:'Python / JSON / Markdown',description,executed_at:now,...query}};
  for(const list of [a.sources,a.manifest.sources]) {
    const i=list.findIndex(x=>x.id===id);if(i<0)list.push(structuredClone(s));else list[i]=structuredClone(s);
  }
}
source('proposer_screen','Training-only proposer screen — immutable result audit','results/proposer-screen-audit.json',
  `Read with PROPOSER_SCREEN_PROTOCOL.md and results/PROPOSER_SCREEN_FINDINGS.md. Results SHA-256 ${fresh.archive_sha256}; source SHA-256 ${fresh.source_sha256}. All 80 recorded episodes regraded; 198 completed calls reconciled. Ten training tasks, no development/test opening, no promotion; not an efficacy experiment.`);
source('proposer_screen_rows','Paired proposer screen — exact candidate outcomes','reports/coauthor-executive/proposer_screen.sql',
  'Executed presentation-only query of results/proposer-screen-audit.json, freshly reconciled with the pinned archive. All six scheduled slots plus H0 retained in the table. Chart excludes the single abstention because it has no task outcome; it is not plotted as zero. The executor is the same 1.5B model for every row.',
  {engine:'SQLite 3 with JSON1 and CLI readfile',language:'SQL',sql,tables_used:['results/proposer-screen-audit.json'],filters:['Ten original-generator training fixtures, dataset seed 92517; no development/test data.'],metric_definitions:['Solved = training success fraction × ten attempted tasks.','Lost = H0-solved training cases failed by the candidate; denominator six.','Mean task tokens = completed input/output generation tokens across ten episodes, including failed tasks.']});
source('current_audit','Current report verification — four pilots plus training-only screen','reports/coauthor-executive/proposer-screen-refresh-audit.json',
  'Fresh archive checks: 340 earlier pilot episode grades plus 80 training-screen episode grades. These are repeated evaluations, not 420 independent problems. 125 local software tests pass. Does not establish external review, authenticity, domain utility or main-study readiness.');

set('title',block('title').body.replace('Four completed pilots + latest software-readiness checkpoint','Four completed pilots + paired proposer screen'));
set('technical_summary',`## Executive research summary

> **We have an auditable experimental pipeline—not yet evidence that ROHO improves agents.** The latest training-only screen produced five valid edits, and all five reduced success. The main regression-gate comparison is still untested.

- **Latest measured result:** a fixed Qwen2.5-1.5B executor solved **6/10** training tasks. Two 1.5B-proposed edits solved **4/10 and 2/10**; three 7B-NF4-proposed edits solved **3/10, 3/10 and 4/10**. One further slot abstained. No edit met the prespecified training-usefulness rule.
- **What the failure reveals:** the model-generated instructions often narrowed a reusable agent to one file-conversion task. This motivates testing the optimizer's scope and preservation context. It does not establish a cause or show that a larger proposer cannot help elsewhere.
- **Evidence quality:** four earlier pilots and the new training-only screen have been audited, including grade reconstruction across **420 recorded episodes**. These repeat tasks, candidates and baselines; they are not 420 independent benchmark problems or external peer review.
- **Readiness:** **125 local software tests** pass. A candidate benchmark and evaluator/analysis prototypes exist, but the benchmark still needs independent review and the full study remains unrun.
- **Paper status:** the seven-page LaTeX working draft covers the four earlier pilots. **It does not yet include this new screen.** Final author approval and arXiv submission remain outstanding.
- **Recommended decision:** hold main-scale runs and efficacy claims. Agree the narrow contribution, review benchmark validity, and freeze one controlled test of useful proposal generation before spending more compute.

**Fast read:** this summary → latest screen → co-author decisions. **Full review:** continue through preserved pilot history, executed methods, theory, literature overlap, product alignment and reproducibility.`);
set('definitions',block('definitions').body.replace('The first pilot has five final-test tasks; each follow-up has ten. All use the same five template families.','The first pilot has five final-test tasks; the three later pilots each have ten. The new proposer screen has ten training tasks and no development or final-test set. All use the original five template families.').replace('- **Evidence levels:**','- **Screen labels:** S means the 1.5B float32 proposer; L means the 7B NF4 proposer. The digit is the zero-based scheduled slot. Every candidate is executed by the same frozen 1.5B model.\n- **Evidence levels:**'));

const md=(id,body,sourceId='proposer_screen')=>({id,type:'markdown',body,sourceId});
const additions=[
  md('proposer_screen_result',`## Latest result — both proposer configurations missed the feasibility signal

The new paired screen held the **task executor** fixed and varied the **proposer configuration**: Qwen2.5-1.5B in float32 versus Qwen2.5-7B in NF4 quantization. Both received the same H0 failure evidence and three scheduled slots. All five valid, globally distinct edits changed the system prompt, and activation was observed.

The bars compare successes on the **same ten training tasks**. H0 solved six; every candidate solved fewer, with no newly solved case. S0 abstained and is retained in the table, not misrepresented as a zero-success evaluation. Lower token use accompanied lower success; it is **not an efficiency improvement**.

No development or final-test batch was generated or opened, and no harness was promoted. Size and quantization changed together, so this is not a clean causal estimate of model size.`),
  {id:'proposer_screen_chart_block',type:'chart',chartId:'proposer_screen_success'},
  md('proposer_screen_exact',`## All slots are retained, including the abstention

Training success uses ten tasks per evaluated harness; losses use the **six H0-solved cases** as denominator. The prespecified training-usefulness rule required no success decrease, mean tokens at most 110% of H0, and either higher success or at least 5% token saving. The feasibility signal additionally required an activated change.

Every evaluated edit failed on training regression—not on the cost cap. This is a descriptive training-only screen, **not the ROHO development gate**, and its three slots per configuration do not justify a significance claim.`),
  {id:'proposer_screen_table_block',type:'table',tableId:'proposer_screen_table'},
  md('proposer_screen_mechanism',`## The proposals confused a local repair with the agent's overall job

One small-proposer edit told the agent to uppercase a file but invented a different destination filename. The other referred to an unavailable evaluator tool. All three larger-proposer edits rewrote the reusable instruction around a read/uppercase/write workflow. Generated explanations included unsupported statements; they are model outputs, not established mechanisms.

The shared evidence contained the first three H0 failures: two uppercase cases and one multi-tool case. It did not include representative successful workflows or an explicit distribution-wide preservation contract. **Insufficient scope context is a plausible hypothesis, not a demonstrated cause.**

The next defensible contrast would vary that scope/preservation context while holding the models, operators and gates fixed. Freeze it prospectively on a new training fixture set; retain abstentions and failures. Do not hand-repair candidates or keep resampling until one works.`),
  md('proposer_screen_design',`## Paired screen — frozen execution and observed repeat stability

- **Task executor and small proposer:** Qwen2.5-1.5B-Instruct, revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306, float32.
- **Larger proposer:** Qwen2.5-7B-Instruct, revision a09a35458c702b33eeacc393d103063234e8bc28, NF4 double quantization, float32 computation and non-quantized modules.
- **Environment:** free Kaggle Tesla T4, CUDA device 0, Torch 2.10.0+cu128. Roles loaded sequentially, not simultaneously.
- **Fixtures:** dataset seed 92517; two training cases in each original task family. Search seed 20260925; three fixed slots per configuration, all starting from H0 rather than recursively accepted parents.
- **Bounds:** six task steps, 192 output tokens per task call, 8,192-token context, two history pairs and a cooperative 120-second task limit. A separate parent watchdog capped each phase at 1,200 seconds.
- **No human rescue:** unchanged finite diagnosis, staged plans and effective-v2 edit masks; invalid outputs, duplicates or abstentions consume slots. No replacement, automatic retry or promotion.

H0 was evaluated twice before proposing and once after reloading. All three runs matched exactly in graded outcomes, answers, termination, token counts and generated text. This establishes stability for these observed repetitions, not universal determinism or population reliability.`),
  md('proposer_screen_accounting',`## Auditability improved; compute accounting still has an explicit exclusion

The screen records **80 task episodes**, **198 completed generation calls** and **56,901 input-plus-output generation tokens**. The 80 episodes are three baseline repetitions and five candidate evaluations of ten tasks. The hash-chained reservation ledger has no pending or unattributed completed call.

Four forward-only finite-logit probes sit outside that generation ledger: **144 known input tokens and about 1.819 seconds**. Report them separately; they are not free computation. Completed generation took about **298.7 seconds**; the four phase wall times totaled **571.3 seconds**, including loading/startup. Neither is the entire GPU allocation, energy or monetary cost.

The archive audit reconciles grades, candidate identity, activation, costs and raw-to-candidate correspondence. Six deliberate temporary artifact corruptions were rejected. These checks do not prove trace authenticity, full tool replay, security against a same-user adversary or independently reviewed task design.

The private notebook was saved as Version 5 and the session was recorded stopped. This report refresh launches no new GPU work.`),
  md('prior_pilots_boundary',`## Earlier evidence — four exploratory pilots, preserved unchanged

The following sections retain the earlier pilot results and explain the path to the paired proposer screen. Their final-test scores are not directly comparable with the new training-only outcomes. Different fixture seeds and controller versions also prohibit reading the historical sequence as a learning curve.`)
];
a.manifest.blocks.splice(a.manifest.blocks.findIndex(b=>b.id==='staged_result'),0,...additions);
a.snapshot.datasets.proposer_screen_rows=rows;
a.snapshot.datasets.proposer_screen_chart=rows.filter(r=>r.status!=='Abstained');
a.manifest.charts.push({
  id:'proposer_screen_success',title:'Training successes by candidate',
  subtitle:'Same ten tasks; H0 is fixed. S = 1.5B float32 proposer; L = 7B NF4 proposer. S0 abstained.',showDescription:true,
  intent:'comparison',question:'Did any proposed harness retain or improve H0 training success?',
  rationale:'Six paired configurations on one fixed task set; zero-based bars show absolute successes. No trend, causal model-size effect or uncertainty interval is implied.',
  type:'bar',dataset:'proposer_screen_chart',sourceId:'proposer_screen_rows',
  encodings:{x:{field:'label',type:'nominal',label:'Harness / proposal slot'},y:{field:'solved',type:'quantitative',format:'number',label:'Solved of ten training tasks'},tooltip:[
    {field:'proposer',type:'text',label:'Proposer configuration'},
    {field:'success_display',type:'text',label:'Solved / attempted'},
    {field:'losses_display',type:'text',label:'Lost / H0-solved'},
    {field:'mean_tokens',type:'quantitative',format:'number',label:'Mean task tokens'},
    {field:'component',type:'text',label:'Changed component'}]},
  xAxisTitle:'Harness / proposal slot',yAxisTitle:'Training successes (of ten)',valueFormat:'number',maxRows:6,compatibleTypes:['bar','horizontalBar']
});
a.manifest.tables.push({id:'proposer_screen_table',title:'Complete paired-screen outcomes',
  subtitle:'H0 plus all six scheduled slots. Task tokens include failed tasks; abstention is not a task score.',showDescription:true,
  dataset:'proposer_screen_rows',sourceId:'proposer_screen_rows',density:'spacious',defaultSort:{field:'label',direction:'asc'},
  columns:[['label','Candidate'],['proposer','Proposer'],['success_display','Solved / 10'],['losses_display','Lost / 6'],['mean_tokens','Mean tokens'],['decision','Outcome']].map(([field,label])=>({field,label,type:field==='mean_tokens'?'number':'text',align:field==='mean_tokens'?'right':'left',...(field==='mean_tokens'?{format:'number'}:{})}))});

set('staged_result',block('staged_result').body.replace('## Latest result —','## Previous staged pilot —'),'staged_results');
set('staged_costs',block('staged_costs').body.replace('The latest archive records','The staged archive records'),'staged_results');
set('pilot_chronology',block('pilot_chronology').body.replace('every completed pilot','the four earlier completed pilots'),'current_audit');
set('implementation_update',`## Implementation status — execution and software validation are different

The earlier staged run used a frozen source with **64 tests**. The new proposer screen's frozen source passed **125 tests** on Kaggle, and the current local suite passes **125**. These are software checks, not 125 empirical research observations.

Four earlier archives account for **340 regraded episodes**; the new training-only screen adds **80**. Each result remains attached to its original protocol and immutable archive. Historical raw proposals and rejected slots are unchanged.

The screen exercises a shared, sequential generation reservation ledger across proposer and executor roles. It does not complete the main-study evaluator/controller integration, validate interrupted forward-only diagnostic accounting or establish benchmark independence. The next sections distinguish tested software from unverified research assumptions.`,'current_audit');
set('limitations',block('limitations').body.replace('Five or ten final tasks per run, one search seed per design,','Five or ten final tasks per pilot and ten training tasks in the new proposer screen, one search seed per design,').replace('One small model, generic synthetic tool tasks,','One small task executor and two proposer configurations, generic synthetic tool tasks,'));
set('manuscript_progress',block('manuscript_progress').body.replace('Both authors and the University of Birmingham affiliation are included as supplied.','Both authors and the University of Birmingham affiliation are included as supplied. **The new paired proposer screen is in this briefing, but has not yet been integrated into that manuscript.**'));
set('recommendation',block('recommendation').body.replace('Effective edits are possible, but the latest prompt over-specialized and all evaluated edits regressed on training. Review training-only evidence; decide whether to change the proposer, evidence representation or repair vocabulary. Bundle changes only if causal attribution is not the claim.','The paired screen shows that neither tested proposer configuration produced a training-useful edit. Review the task-specific rewrites and the missing reusable-agent preservation context. Prefer one prospectively frozen contrast of that context with models, operators and gates held fixed; do not assume more parameters alone will fix the problem.'));
set('coauthor_questions',block('coauthor_questions').body.replace('Review the observed over-specialization and decide whether another prospectively frozen proposer study is justified.','Review the five harmful prompt edits and decide whether a prospectively frozen scope/preservation-context contrast is justified. Identify one variable to change and an honest stopping rule.'));
set('reproducibility',block('reproducibility').body
  .replace('**Current verification:** 113 local software tests pass. Archive audits and independent grade reconstruction were rerun for this briefing: 30 original, 90 contract, 120 finite-label and 100 staged episodes—340 recorded episodes in total.','**Current verification:** 125 local software tests pass. Four pilot audits cover 30 original, 90 contract, 120 finite-label and 100 staged episodes. The new proposer-screen audit adds 80 training-only episodes: 420 recorded episodes in total, not 420 independent tasks.')
  .replace('**Latest preserved run:** staged private notebook Quick Save Version #4 was saved without rerun; the GPU session was recorded stopped after archive verification.','**Latest preserved run:** private notebook Version #5 contains the paired proposer screen and was recorded saved successfully; the GPU session was recorded stopped. New results SHA-256: 753fae6ac3bd1c1ac5d32da2d2558dc684834a9ec3e0d766d151c43fe933a15c. Executed source SHA-256: 812358c1c99d0c0a800c577fa937a87491a332e5267f6445b388144656b5c300. Run scripts/audit_proposer_screen.py against results/roho-proposer-screen-results.zip to recheck without model inference.')
  .replace('**node reports/coauthor-executive/update_readiness.mjs**','**node reports/coauthor-executive/update_proposer_screen.mjs**'));
a.manifest.description='Co-author research briefing · four audited pilots + paired proposer screen · evidence, methods, limitations and decisions';
a.manifest.generatedAt=a.snapshot.generatedAt=now;

// Narrow dependent updates only: historical numbers and presentation survive.
for (const [id,data] of Object.entries(previous.snapshot.datasets)) assert.deepEqual(a.snapshot.datasets[id],data);
for(const key of ['charts','cards','tables']) for(const item of previous.manifest[key]) assert.deepEqual(a.manifest[key].find(x=>x.id===item.id),item);
assert.deepEqual(a.manifest.blocks.filter(b=>previous.manifest.blocks.some(p=>p.id===b.id)).map(b=>b.id),previous.manifest.blocks.map(b=>b.id));
const changed=previous.manifest.blocks.filter(b=>JSON.stringify(b)!==JSON.stringify(block(b.id))).map(b=>b.id);
const allowed=['title','technical_summary','definitions','staged_result','staged_costs','pilot_chronology','implementation_update','limitations','manuscript_progress','recommendation','coauthor_questions','reproducibility'];
assert.ok(changed.every(id=>allowed.includes(id)));
writeFileSync(resolve(here,'artifact.json'),JSON.stringify(a,null,2)+'\n');
const receipt={checked_at:now,scope:'Existing-results HTML refresh; no new model run',tests,pilot_audits:prior,screen_audit:fresh,episodes_regraded:420,
  changed_blocks:changed,added_blocks:additions.map(b=>b.id),historical_datasets_unchanged:true,historical_visuals_unchanged:true,
  query_sha256:hash('reports/coauthor-executive/proposer_screen.sql'),screen_source_sha256:fresh.source_sha256,
  manuscript_screen_integration:false,not_submission_ready:true};
writeFileSync(resolve(here,'proposer-screen-refresh-audit.json'),JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify({tests,episodes_regraded:420,blocks:a.manifest.blocks.length,charts:a.manifest.charts.length,tables:a.manifest.tables.length,changed,added:additions.map(b=>b.id)}));
