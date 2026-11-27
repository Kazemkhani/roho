// Refresh only software-readiness statements; preserve all empirical evidence.
import {readFileSync, writeFileSync, existsSync} from 'node:fs';
import {resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../..');
const read = p => readFileSync(resolve(root,p),'utf8');
const hash = p => createHash('sha256').update(readFileSync(resolve(root,p))).digest('hex');
const baseline = resolve(here,'artifact-before-readiness.json');
if (!existsSync(baseline)) writeFileSync(baseline, readFileSync(resolve(here,'artifact.json')));
const previous = JSON.parse(readFileSync(baseline,'utf8'));
const a = structuredClone(previous);
const run = spawnSync('python3',['-m','unittest','discover','-s','tests','-q'],{cwd:root,encoding:'utf8'});
assert.equal(run.status,0,run.stderr);
const tests = Number(run.stderr.match(/Ran (\d+) tests/)?.[1]);
assert.ok(tests >= 113);
const evidence = JSON.parse(execFileSync('python3',['-c','import json; from paper.build_evidence import evidence; print(json.dumps(evidence()))'],{cwd:root,encoding:'utf8'}));
assert.equal(evidence.length,4);
assert.equal(evidence.reduce((n,r)=>n+r.independently_regraded_episodes,0),340);
assert.ok(evidence.every(r=>r.promotions===0));
for (const [i,r] of evidence.entries()) {
  const displayed = a.snapshot.datasets.pilot_inventory[i];
  for (const [field,key] of Object.entries({tokens:'completed_tokens',calls:'completed_calls',episodes:'independently_regraded_episodes',promotions:'promotions'})) assert.equal(displayed[field],r[key]);
}
assert.equal(hash('dist/roho-evaluator-review-source.zip'),'05ecab49d4f6be14a2acea8c7dc800d1e758e56787532661ae10505d87bf9de8');
const now = new Date().toISOString();
const block = id => {const b=a.manifest.blocks.find(b=>b.id===id);assert.ok(b,id);return b;};
const set = (id,body,sourceId) => {const b=block(id);b.body=body;delete b.sourceId;if(sourceId)b.sourceId=sourceId;};
function source(id,label,path,description) {
  const s={id,label,path,query:{engine:'Reviewed local ROHO source and checks',language:'Python / JSON / Markdown',description,executed_at:now}};
  for (const list of [a.sources,a.manifest.sources]) {const i=list.findIndex(x=>x.id===id);if(i<0)list.push(structuredClone(s));else list[i]=structuredClone(s);}
}
source('current_audit','Current software checks — not a new model experiment','reports/coauthor-executive/readiness-audit.json',`${tests} local unittest checks pass. Four immutable archive audits and 340 episode-grade reconstructions pass. Frozen staged GPU source had 64 tests; later tests are local software validation, not empirical observations.`);
source('benchmark_readiness','Candidate benchmark and independent-review requirements','benchmark/REVIEW.md','Read with output/benchmark-review/CATALOGUE.md and manifest.json. Sixty candidate mechanisms, 360 public review fixtures, separately written but not independently authored reference algorithms. No protected main-test generation or model measurement.');
source('evaluator_readiness','Separate-process evaluator prototype and tested limitations','EVALUATOR_BOUNDARY.md','Read with roho/evaluator_process.py and tests/test_evaluator_process.py. CPU scripted fixtures exercise confidentiality at the API boundary and worker deadlines. No malicious same-user security guarantee, GPU-path validation or complete proposer cost accounting.');
source('analysis_readiness','Frozen-identity analysis prototype and remaining integration','ANALYSIS_READINESS.md','Read with roho/provenance.py, scripts/analyze_paired.py and tests/test_provenance.py. Exact manifest coverage, source identities and batch seals tested on synthetic records only; no empirical main-study intervals.');

set('title',block('title').body.replace('Evidence through the completed staged-proposer pilot','Four completed pilots + latest software-readiness checkpoint'));
set('technical_summary',block('technical_summary').body.replace('- **Writing status:**',`- **Since the GPU pilots:** ${tests} local software tests now pass; a candidate grouped benchmark, separate-process development evaluator and frozen-identity analysis checks exist. These are research infrastructure, not new empirical results or an independently reviewed benchmark.\n- **Writing status:**`));
set('implementation_update',`## Implementation status — execution and software validation are different

The staged GPU run used a frozen source with **64 software tests**. The current local suite passes **${tests}**. Later benchmark, evaluator-process and provenance checks did not run inside that experiment and must not be counted as improved model performance.

All four result archives were checked again for this briefing. Grade reconstruction agrees across **340 recorded episodes**, and every final harness still equals H0. Historical scores, raw model proposals and rejected slots are unchanged.

The new software reduces specific integrity risks, but the main study is not yet executable under a fully reviewed and integrated protocol. The next three sections distinguish implemented checks from what remains unverified.`, 'current_audit');
const additions = [
  {id:'benchmark_readiness',type:'markdown',sourceId:'benchmark_readiness',body:`## Benchmark review — 60 candidate mechanisms, not 60 proven independent groups

The draft now includes **60 candidate mechanisms**, 12 in each of five task families, with **360 public review fixtures**. Explicit task contracts, separately written reference algorithms, known-answer cases and negative grading checks exist. These are software fixtures, not language-model results or protected final-test observations.

An early audit found **11 groups with constant answers** across six apparently varied fixtures. The recipes were corrected and answer-variation checks added before any main model run. This removes one shortcut; it does not prove task difficulty or independence.

**Saksham's review task:** examine task correctness, oracle correctness, realistic difficulty and shared solution structures. Joins, traversals, overlays, filtering and aggregation recur across labels. Merge or jointly split overlapping groups; do not preserve a target count by renaming variants. The reference solver was written separately by the same assistant, not by an independent researcher.

The review packet is identified in the section's source details. A future domain study still needs an actual business acceptance set. No patient data, clinical outcomes, trading performance or company-repository results are represented here.`},
  {id:'evaluator_readiness',type:'markdown',sourceId:'evaluator_readiness',body:`## Evaluator boundary — less accidental leakage, not a security certification

A spawned evaluator process now owns development prompts, reference answers and full traces. The optimizer-facing interface returns bounded training evidence, resource summaries and gate decisions; it offers no development-trace dump or final-test endpoint. Private canary tests verify the intended interface behavior.

Parent-side deadlines terminate the owned worker in CPU fixture tests. A timeout is recorded as an interruption with unknown in-flight cost, not as a completed failure or a free retry. The original pilots retain their original cooperative timeout semantics.

**Limits:** this is not a sandbox against another process running as the same operating-system user. Gate feedback and timing still leak information. The pinned-model GPU path, full controller integration, protected test custody and shared proposer/evaluator budget remain unverified or unfinished. A passing scripted test double is not a successful local-model experiment.`},
  {id:'analysis_readiness',type:'markdown',sourceId:'analysis_readiness',body:`## Analysis integrity — freeze the expected experiment, not just the supplied rows

The analysis prototype now requires an expected pre-test manifest and retained digest, plus a post-collection batch seal. It checks exact task × arm × search-seed × attempt coverage. A task removed from every arm no longer escapes an ordinary pairing check. Changed model, evaluator, harness, task identities or sealed outcomes are rejected.

Bootstrap settings and practical margins are read from the frozen manifest. Undefined regression denominators remain undefined; synthetic fixtures are labeled as non-empirical. The prospective analysis retains paired observations and resamples structural groups within task families.

**Limits:** matching hashes prove consistency, not authenticity, independent review or that a freeze happened before test inspection. The real collection writer, independently retained trust anchor, reviewed groups, precision analysis and repeat design still need integration. **No main-study confidence interval, p-value or primary-hypothesis result exists.**`}
];
a.manifest.blocks.splice(a.manifest.blocks.findIndex(b=>b.id==='implementation_update')+1,0,...additions);
set('main_study',block('main_study').body.replace('Before execution: build and independently audit the grouped benchmark; validate reference solvers and negative cases; measure repeated H0 stability; integrate and validate the new component-activation traces; complete interrupted-call metering and enforceable limits; measure throughput; and finish provenance binding, precision checks and the analysis freeze. The current pilot shares templates across splits and has a cooperative, not preemptive, timeout.','Before execution: independently review the implemented candidate benchmark and its possible group overlaps; integrate the separate-process evaluator and manifest-bound collector; measure repeated H0 stability and realistic throughput; coordinate proposer/evaluator budgets and interrupted-call accounting; then finish precision checks and the analysis freeze. The pilot data still share templates across splits. The new CPU-tested process deadline does not retroactively change the pilots or establish GPU recovery behavior.'));
set('recommendation',block('recommendation').body.replace('**Build a structurally distinct benchmark.** Audit task contracts, separately implemented reference solvers, adversarial grading cases and group-disjoint splits.','**Independently review the candidate benchmark.** The 60-mechanism draft exists; audit its task contracts, separately implemented reference solvers, adversarial grading cases and group-disjoint split assumptions.'));
set('coauthor_questions',block('coauthor_questions').body.replace('**Benchmark independence:** nominate an independent reviewer for structural task groups, reference solutions and failure severity.','**Benchmark independence:** review the 60-mechanism draft and public review packet, or nominate an independent reviewer for structural task groups, reference solutions and failure severity.'));
set('limitations',block('limitations').body.replace('The timeout is cooperative, not preemptive.','The completed pilots used a cooperative, not preemptive, timeout; later CPU process-deadline tests do not validate a hung GPU kernel.'));
set('reproducibility',block('reproducibility').body.replace('**Current verification:** 71 local software tests pass.',`**Current verification:** ${tests} local software tests pass.`).replace('**node reports/coauthor-executive/update_staged.mjs**','**node reports/coauthor-executive/update_readiness.mjs**'));
a.manifest.generatedAt=a.snapshot.generatedAt=now;
a.manifest.description='Co-author research briefing · four audited pilots · current software readiness · methods, limits and decisions';

// No empirical rows, native chart/card/table specifications or historical block
// ordering may change during a software-readiness refresh.
assert.deepEqual(a.snapshot.datasets,previous.snapshot.datasets);
for (const k of ['charts','cards','tables']) assert.deepEqual(a.manifest[k],previous.manifest[k]);
assert.deepEqual(a.manifest.blocks.filter(b=>previous.manifest.blocks.some(p=>p.id===b.id)).map(b=>b.id),previous.manifest.blocks.map(b=>b.id));
const changed = previous.manifest.blocks.filter(b=>JSON.stringify(b)!==JSON.stringify(block(b.id))).map(b=>b.id);
const allowed = ['title','technical_summary','implementation_update','main_study','recommendation','coauthor_questions','limitations','reproducibility'];
assert.ok(changed.every(id=>allowed.includes(id)));
writeFileSync(resolve(here,'artifact.json'),JSON.stringify(a,null,2)+'\n');
const receipt={checked_at:now,scope:'Software-readiness refresh only; no new model runs',tests,archives:evidence,episodes_regraded:340,changed_blocks:changed,added_blocks:additions.map(b=>b.id),empirical_datasets_unchanged:true,visual_specifications_unchanged:true,source_sha256:Object.fromEntries(['benchmark/REVIEW.md','EVALUATOR_BOUNDARY.md','ANALYSIS_READINESS.md'].map(p=>[p,hash(p)]))};
writeFileSync(resolve(here,'readiness-audit.json'),JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify({tests,archives:evidence.length,episodes_regraded:340,blocks:a.manifest.blocks.length,changed,added:additions.map(b=>b.id)}));
