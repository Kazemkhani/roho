// Rebuild the full co-author report without changing any experimental evidence.
import {readFileSync, writeFileSync, existsSync} from 'node:fs';
import {resolve, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../..');
const read = p => JSON.parse(readFileSync(resolve(root, p), 'utf8'));
const py = args => JSON.parse(execFileSync('python3', args, {cwd:root, encoding:'utf8'}));
const evidence = py(['-c', 'import json; from paper.build_evidence import evidence; print(json.dumps(evidence()))']);
assert.equal(evidence.length, 4);
const staged = py(['scripts/audit_contract_smoke.py', 'results/roho-staged-smoke-results.zip', '--profile', 'staged', '--expected-source-sha', '4fa65c7194c7ef65987ea6cca87c095b3d3a351b099f5be02c71026669cd3c87']);
assert.equal(staged.audit, 'passed');
assert.equal(staged.distinct_evaluated_candidates, 4);
assert.equal(staged.proposal_abstentions, 8);
assert.equal(staged.feasibility_threshold_met, false);
const build = read('paper/generated/build_receipt.json');
assert.equal(build.clean_rebuild, 'passed');
assert.equal(createHash('sha256').update(readFileSync(resolve(root,build.archive))).digest('hex'), build.archive_sha256);
const testRun = execFileSync('python3', ['-m','unittest','discover','-s','tests','-q'], {cwd:root, encoding:'utf8',stdio:['pipe','pipe','pipe']});
const baseline = resolve(here,'artifact-before-staged.json');
if (!existsSync(baseline)) writeFileSync(baseline, readFileSync(resolve(here,'artifact.json')));
const previous = JSON.parse(readFileSync(baseline,'utf8'));
const a = structuredClone(previous);
const now = new Date().toISOString();
const block = id => a.manifest.blocks.find(b=>b.id===id);
const md = (id,body,sourceId) => ({id,type:'markdown',body,...(sourceId?{sourceId}:{})});
const set = (id,body,sourceId) => {Object.assign(block(id),{body});delete block(id).sourceId;if(sourceId)block(id).sourceId=sourceId;};
const before = (id,items) => a.manifest.blocks.splice(a.manifest.blocks.findIndex(b=>b.id===id),0,...items);
function source(id,label,path,description,extra={}) {
  const s={id,label,path,query:{engine:'Reviewed immutable ROHO artifacts',language:'Python / JSON',description,executed_at:now,...extra}};
  for(const sources of [a.sources,a.manifest.sources]) {const i=sources.findIndex(s=>s.id===id);if(i<0)sources.push(structuredClone(s));else sources[i]=structuredClone(s);}
}
source('staged_results','Staged pilot: archive, decisions and completed-call accounting','results/staged-smoke-audit.json',`Recomputed from results/roho-staged-smoke-results.zip by scripts/audit_contract_smoke.py --profile staged. Archive SHA-256 ${staged.archive_sha256}; source SHA-256 ${staged.source_zip_sha256}. All scheduled slots retained. ${staged.episodes} task episodes; neither independent tasks nor main-study evidence.`);
source('staged_mechanisms','Staged pilot candidate edits and observed activation','results/STAGED_SMOKE_FINDINGS.md','Read with the frozen state.json decisions and episode activation_events in results/roho-staged-smoke-results.zip. Four evaluated candidates, two globally unique hashes; all rejected for training regression. Model explanations are not causal evidence.');
source('four_pilot_evidence','Four immutable pilots: independent reconstruction','reports/coauthor-executive/update_staged.mjs','This report calls paper.build_evidence.evidence(), which hash-checks all four archives, recomputes controller audits, independently reconstructs episode grades, and checks identical final-arm outcomes before collapsing each pilot. No archived model code is executed. Original: 30 episodes; contract: 90; finite-label: 120; staged: 100. Descriptive inventory, not pooled efficacy.');
source('current_audit','Current local software validation','tests/','python3 -m unittest discover -s tests -q: 71 tests passed during this refresh. Frozen staged GPU source contained 64 tests. Seven later regrading tests did not run inside the frozen GPU experiment.');
source('manuscript_status','Working manuscript and clean-build receipt','paper/generated/build_receipt.json',`Seven-page LaTeX working draft; clean Tectonic rebuild passed. Read with paper/STATUS.md and paper/QA_2026_09_22.md. Working source archive ${build.archive}; SHA-256 ${build.archive_sha256}. Buildability is not empirical completion, peer review, author approval or arXiv submission.`);
source('novelty_audit','Bounded closest-mechanism and claim audit','NOVELTY_AND_CLAIM_AUDIT.md','Saved 22 September 2026 literature audit, including HarnessLens source reading at commit 369a5c8c7856902bed25024c293db61779b2c9f0. No reproduction or priority proof.');
source('theory_draft','Elementary retention analysis in working manuscript','paper/sections/retention_theory.tex','Elementary proofs and fixed-candidate probability illustrations, not new-theorem claims or pilot confidence intervals. Now integrated in the compiled working manuscript; main study remains unrun.');

a.manifest.generatedAt=a.snapshot.generatedAt=now;
a.manifest.description='Research co-author edition · four audited pilots · methods, evidence limits, manuscript status and decisions';
a.package_info={...a.package_info,evidenceStage:'Four exploratory pilots; main study unrun; compiled working draft, not submission-ready'};
set('title','# ROHO research briefing\n\n**CO-AUTHOR EDITION · RESULTS / METHODS / RESEARCH DECISIONS**\n\nSaksham Mishra & Amir Hossein Kazemkhani · University of Birmingham\n\n**22 September 2026 · Evidence through the completed staged-proposer pilot**\n\nPrivate local handoff · Standalone HTML · Working research, not a submitted paper.');
set('technical_summary',`## Executive research summary

> **We have an auditable experimental pipeline—not yet evidence that ROHO improves agents.** All four completed exploratory pilots retained the starting harness. The main gate comparison remains unexercised.

- **Latest measured result:** 12 scheduled candidate slots produced eight abstentions and four evaluated edits, comprising two globally unique harnesses. Every evaluated edit reduced training success; none reached the development acceptance predicate or was promoted. All five final arms retained H0 and solved **6/10** final tasks.
- **What changed:** the latest edits genuinely altered model inputs or execution. However, the directed edit replaced a general instruction with one task-specific directive. This moves the diagnostic question from output formatting toward useful proposal generation; it does not isolate a causal explanation.
- **Evidence quality:** all four archives pass independent code-based checks, including grade reconstruction across **340 recorded episodes**. Episodes repeat tasks across arms and candidates; they are not 340 independent benchmark problems. The checks are not external peer review.
- **Writing status:** a **seven-page LaTeX working manuscript** exists, compiles and cleanly rebuilds. It explicitly reports the failed feasibility pilots. The main study, independent benchmark review, final author approval and arXiv submission remain outstanding.
- **Recommended decision:** do not scale or claim superiority yet. Agree the narrow research contribution, independently review benchmark validity, and test a prospectively frozen proposal design that can actually reach the gate comparison.

**Fast read:** summary → latest evidence → co-author decisions. **Full review:** continue through preserved pilot history, executed methods, theory, literature overlap, product alignment and reproducibility.`);

const textcol=(field,label)=>({field,label,type:'text',align:'left'});
const numcol=(field,label)=>({field,label,type:'number',format:'number',align:'right'});
function table(id,title,subtitle,dataset,sourceId,columns,sortField) {
  a.manifest.tables.push({id,title,subtitle,showDescription:true,dataset,sourceId,density:'spacious',defaultSort:{field:sortField,direction:'asc'},columns});
  return {id:id+'_block',type:'table',tableId:id};
}
a.snapshot.datasets.staged_progress=[
  {stage:'Scheduled slots',count:staged.scheduled_slots,denominator:12,meaning:'All recorded, including eight abstentions'},
  {stage:'Valid candidate slots',count:staged.distinct_evaluated_candidates,denominator:12,meaning:'Four arm-scoped candidates; two globally unique hashes'},
  {stage:'Development gate entries',count:staged.development_gate_entries.length,denominator:12,meaning:'Only after common eligibility; development rollouts still occurred'},
  {stage:'Promoted edits',count:Object.values(staged.final_test).filter(r=>r.promoted).length,denominator:12,meaning:'Updates to the deployed final harness'}
];
const stageSQL=readFileSync(resolve(here,'staged_progress.sql'),'utf8');
const stageRows=JSON.parse(execFileSync('sqlite3',['-json',':memory:'],{cwd:root,input:stageSQL,encoding:'utf8'}));
assert.deepEqual(stageRows,a.snapshot.datasets.staged_progress);
source('staged_progress','Executed staged-pilot progression query','reports/coauthor-executive/staged_progress.sql','Presentation-only SQLite transformation of results/staged-smoke-audit.json. The underlying audit was freshly recomputed from the pinned immutable staged archive and matched the saved results. All twelve slots retained.',{engine:'SQLite 3 with JSON1 and CLI readfile',language:'SQL',sql:stageSQL});
const chart=structuredClone(a.manifest.charts.find(c=>c.id==='latest_candidate_progress'));
Object.assign(chart,{id:'staged_candidate_progress',title:'Candidate progression in the staged pilot',subtitle:'Twelve scheduled slots; four evaluated edits; no gate entry or promotion.',dataset:'staged_progress',sourceId:'staged_progress',rationale:'Four zero-based stage counts show where the prespecified feasibility path stopped. Not a cross-pilot trend.'});
a.manifest.charts.push(chart);
a.snapshot.datasets.staged_arms=Object.entries(staged.final_test).map(([arm,r])=>({arm,configuration:{A:'Fixed H0',B:'Unguided · aggregate · budget 3',C:'Directed · aggregate · budget 3',D:'Directed · task retention · budget 3',E:'Directed · task retention · budget 1'}[arm],solved:`${r.solved} / ${r.n}`,lost:`${r.anchor_regression.lost} / ${r.anchor_regression.previously_solved}`,mean_tokens:r.mean_tokens,optimization_tokens:r.search_tokens,changed:r.promoted?'Yes':'No',success_rate:r.success,harness_sha256:r.harness_sha256}));
const armTable=table('staged_arm_table','Staged pilot final-arm outcomes','Ten paired final tasks per arm; all final harnesses equal H0.','staged_arms','staged_results',[textcol('arm','Arm'),textcol('configuration','Configuration'),textcol('solved','Solved'),textcol('lost','Lost H0 successes'),numcol('mean_tokens','Mean task tokens'),numcol('optimization_tokens','Optimization tokens')],'arm');
a.snapshot.datasets.staged_candidates=[
  {arm:'B',edit:'calculate_first + artifact_exists',train:'1 / 5',dev:'1 / 5',lost:'2 / 3',decision:'Training regression'},
  ...['C','D','E'].map(arm=>({arm,edit:'Same task-specific replacement prompt',train:'2 / 5',dev:'2 / 5',lost:'1 / 3',decision:'Training regression'}))
];
const candidateTable=table('staged_candidate_table','Evaluated staged candidates','H0 solved 3/5 training and 3/5 development tasks; only slot 2 in each learned arm produced a candidate.','staged_candidates','staged_mechanisms',[textcol('arm','Arm'),textcol('edit','Observed edit'),textcol('train','Training'),textcol('dev','Development'),textcol('lost','Lost dev successes'),textcol('decision','Decision')],'arm');
before('latest_results',[
  md('staged_result',`## Latest result — effective edits still failed feasibility

The staged-proposer pilot used the same pinned Qwen2.5-1.5B / float32 / T4 setup, fresh fixtures, one optimization iteration and three slots per learned arm. A finite plan chooses legal changes; separate model calls draft any replacement prompt and explain the proposal. Abstention remains allowed.

The prespecified screen required at least six valid arm-scoped candidates, a solved H0 development task and at least one directed candidate reaching the development predicate. It produced only **four valid candidates**, while H0 solved **3/5** development cases. **No candidate reached the predicate. The screen failed.**

Read the bars as candidate-slot counts: eight slots abstained, four were evaluated, and all four failed common training eligibility. Zero gate entries does not mean no development evaluations took place. No slot was replaced and no output was hand-repaired.`, 'staged_results'),
  {id:'staged_progress_chart',type:'chart',chartId:'staged_candidate_progress'},
  md('staged_diagnosis',`## The observed repair narrowed the task instead of generalizing

The C/D/E replacement prompt was identical: **“Write the sum of values from numbers.json into total.txt.”** It appeared verbatim in every corresponding candidate episode. This is a directive for one task family, not a general argument-validation repair.

B changed tool ordering and added an artifact-existence check. Its ordering changed in all ten candidate train/development episodes; the artifact check ran once. Its generated explanation claimed to create a tool, but the actual change did not. Treat generated rationales as hypotheses, not verified mechanisms.

The table compares each evaluated candidate with H0's 3/5 training and 3/5 development successes. All lost training capability, so the controller rejected them before the arm-specific gate. B bundles two changes; this is not an isolated test of either component.`, 'staged_mechanisms'),
  candidateTable,
  md('staged_arms_interpretation',`## Final ties show baseline retention—not safe improvement

A is fixed H0. B is unguided search with an aggregate gate. C adds failure diagnosis and a component mask. D changes C's gate to task-level retention. E limits D to one changed component instead of three.

All five final arms solved **6/10** tasks with **599.1 mean task tokens**. Each retained H0, with zero losses among six H0-solved cases. This cannot establish optimization effectiveness, method equivalence or regression-safe mutation. The table retains search costs even when the search produced no accepted update.`, 'staged_results'),
  armTable,
  md('staged_costs',`## Search was metered even when it produced no accepted update

The latest archive records **100 task episodes**, **271 completed model calls**, **69,185 input-plus-output tokens** and **261.3 generation seconds**. The shared train/development baseline used 6,017 tokens; final testing used 5,991 per arm. B's search used 5,256 tokens and C/D/E each used 9,319.

Proposal work included 12 plan calls, three prompt calls and four explanation calls. A separate preflight used one call, 41 tokens and about 1.24 seconds. All eight abstentions remain charged. These figures exclude model loading, setup, idle allocation and any interrupted in-flight work; they are not end-to-end latency or monetary cost.`, 'staged_results'),
  md('finite_historical_boundary','## Previous follow-up — the finite-label pilot\n\nThe next stage chart and arm table preserve the preceding pilot unchanged. They explain why the staged representation was investigated. Their scores and costs must not be read as a controlled before/after comparison.')
]);

set('latest_results',block('latest_results').body.replace('## Latest evidence —','## Finite-label evidence —'),'finite_results');
set('latest_gate_detail',block('latest_gate_detail').body.replace('## Why the latest candidates stopped','## Why the finite-label candidates stopped'),'finite_results');
set('latest_arm_interpretation',block('latest_arm_interpretation').body.replace('Every latest arm','Every finite-label arm'),'finite_results');
set('latest_accounting',block('latest_accounting').body.replace('The latest run','The finite-label run'),'finite_results');
a.manifest.tables.find(t=>t.id==='latest_arm_table').title='Finite-label pilot final-arm outcomes';
set('pilot_chronology','## Four pilots expose different engineering bottlenecks\n\nThe inventory retains every completed pilot, including the failed feasibility screens. All final arms retained H0. The original tested proposal plumbing; the follow-ups exposed classifier-contract failures, behaviorally redundant edits, and then effective but harmful edits. **Do not read the test scores as a learning curve:** fixtures, seeds and controller versions differ. No pooled efficacy estimate or isolated before/after effect is justified.','four_pilot_evidence');
a.snapshot.datasets.pilot_inventory.push({order:4,pilot:'22 Sep · staged proposer',split:'5 / 5 / 10',arms:'A B C D E',valid:'4 / 12',directed_gate:0,promotions:0,final:'6 / 10 each',tokens:69185,calls:271,episodes:100,bottleneck:'Abstention and training-regressive edits'});
const inventory=a.manifest.tables.find(t=>t.id==='pilot_inventory_table');
inventory.sourceId='four_pilot_evidence';
inventory.columns.unshift(numcol('order','Sequence'));
inventory.defaultSort={field:'order',direction:'asc'};
// Native tables expose their exact presentation query, while source descriptions
// retain the original archive and independent-audit provenance.
assert.deepEqual(read('paper/generated/evidence_manifest.json').pilots,evidence);
const inventorySQL=`SELECT CAST(key AS INTEGER)+1 AS "order",
 CASE json_extract(value,'$.label') WHEN 'Original' THEN '20 Sep · original'
 WHEN 'Contract' THEN '22 Sep · contract-v2' WHEN 'Finite label' THEN '22 Sep · finite-label'
 ELSE '22 Sep · staged proposer' END AS pilot,
 CASE json_extract(value,'$.label') WHEN 'Original' THEN '5 / 5 / 5' ELSE '5 / 5 / 10' END AS split,
 json_extract(value,'$.valid') || ' / ' || json_extract(value,'$.slots') AS valid,
 json_extract(value,'$.directed_gate_entries') AS directed_gate,
 json_extract(value,'$.test_solved') || ' / ' || json_extract(value,'$.test_n') || ' each' AS final,
 json_extract(value,'$.completed_tokens') AS tokens
 FROM json_each(json_extract(json(readfile('paper/generated/evidence_manifest.json')),'$.pilots')) ORDER BY key;`;
const inventoryRows=JSON.parse(execFileSync('sqlite3',['-json',':memory:'],{cwd:root,input:inventorySQL,encoding:'utf8'}));
for(let i=0;i<inventoryRows.length;i++)for(const [key,value] of Object.entries(inventoryRows[i]))assert.equal(a.snapshot.datasets.pilot_inventory[i][key],value);
source('four_pilot_table','Four-pilot inventory presentation query','paper/generated/evidence_manifest.json','Exact presentation transformation of hash-pinned archive evidence recomputed by paper.build_evidence.evidence() in this refresh. Source, episodes and final-arm equality are checked before each pilot is summarized.',{engine:'SQLite 3 with JSON1 and CLI readfile',language:'SQL',sql:inventorySQL});
inventory.sourceId='four_pilot_table';
const armSQL=readFileSync(resolve(here,'latest_arms.sql'),'utf8').replaceAll('finite-label','staged').replaceAll('enum-smoke-audit.json','staged-smoke-audit.json');
assert.deepEqual(JSON.parse(execFileSync('sqlite3',['-json',':memory:'],{cwd:root,input:armSQL,encoding:'utf8'})),a.snapshot.datasets.staged_arms);
source('staged_arm_rows','Staged final-arm presentation query','results/staged-smoke-audit.json','Exact presentation transformation of final_test in the independently audited staged result archive; no rows dropped.',{engine:'SQLite 3 with JSON1 and CLI readfile',language:'SQL',sql:armSQL});
a.manifest.tables.find(t=>t.id==='staged_arm_table').sourceId='staged_arm_rows';
const decisions=py(['-c',`import json,zipfile; z=zipfile.ZipFile('results/roho-staged-smoke-results.zip'); print(json.dumps([d for d in json.loads(z.read('state.json'))['decisions'] if 'candidate_hash' in d]))`]);
writeFileSync(resolve(here,'staged_decisions.json'),JSON.stringify(decisions,null,2)+'\n');
const candidateSQL=`SELECT json_extract(value,'$.arm') AS arm,
 CASE json_extract(value,'$.components[0]') WHEN 'tool_policy' THEN 'calculate_first + artifact_exists'
 ELSE 'Same task-specific replacement prompt' END AS edit,
 CAST(ROUND(json_extract(value,'$.train.success')*json_extract(value,'$.train.n')) AS INTEGER) || ' / ' || json_extract(value,'$.train.n') AS train,
 CAST(ROUND(json_extract(value,'$.dev.success')*json_extract(value,'$.dev.n')) AS INTEGER) || ' / ' || json_extract(value,'$.dev.n') AS dev,
 json_extract(value,'$.regression.lost') || ' / ' || json_extract(value,'$.regression.previously_solved') AS lost,
 CASE json_extract(value,'$.reason') WHEN 'training_regression' THEN 'Training regression' ELSE json_extract(value,'$.reason') END AS decision
 FROM json_each(json(readfile('reports/coauthor-executive/staged_decisions.json'))) ORDER BY arm;`;
assert.deepEqual(JSON.parse(execFileSync('sqlite3',['-json',':memory:'],{cwd:root,input:candidateSQL,encoding:'utf8'})),a.snapshot.datasets.staged_candidates);
source('staged_candidate_rows','Staged candidate decision presentation query','reports/coauthor-executive/staged_decisions.json','The JSON is a direct extraction of every state.json decision containing candidate_hash from the pinned staged ZIP. Query derives scores, losses and reasons. Read edit descriptions with results/STAGED_SMOKE_FINDINGS.md; that trace review distinguishes two actual configurations.',{engine:'SQLite 3 with JSON1 and CLI readfile',language:'SQL',sql:candidateSQL});
a.manifest.tables.find(t=>t.id==='staged_candidate_table').sourceId='staged_candidate_rows';
set('search_cost_finding',block('search_cost_finding').body.replace('The key current bottleneck','The bottleneck in that pilot'),'evidence_snapshot');
set('limitations',block('limitations').body.replace('The current read_first option is an observed example.','The finite-label read_first option was an observed example. The later effective-v2 vocabulary removed it, and staged traces confirm activation of the evaluated edits; removal of one alias does not prove all remaining choices are behaviorally distinct.'));
set('implementation_update',`## Implementation status — distinguish execution from validation

The latest frozen GPU source passed **64 software tests**. The current local suite passes **71**, including later independent-regrading tests. Local test success is not a new GPU run or proof of evaluator validity.

The staged runtime records exact model inputs, tool ordering and component activation. Finite classification keeps an explicit unknown option; finite proposal plans retain abstention. Prompt text and proposal explanations are used verbatim rather than repaired by a human. A source hash identifies what actually ran.

The paired-analysis implementation is a tested prototype. Main-run provenance binding, independent structural task groups, outcome-stability measurements, precision planning and enforceable in-flight limits remain outstanding.`, 'current_audit');
set('theory_boundary',block('theory_boundary').body.replace('An elementary proof module exists in LaTeX. It is neither a new-theorem claim nor a complete compiled manuscript.','The elementary proof module is now integrated into the compiled working manuscript. It remains explanatory theory, not a new-theorem claim or empirical evidence.'),'theory_draft');
set('literature_position',block('literature_position').body.replace('The primary abstracts below were checked for this briefing; the audit is bounded, not exhaustive.','The following positioning reflects the saved primary-source audit; it is bounded, not exhaustive. It is not a claim that these systems were reproduced.')+`\n\n**Closest implementation distinction:** the saved HarnessLens source audit found analyzer-attributed preservation/recovery checks, rejection on attributed regression and a separate confirmation path. ROHO's gate instead checks raw paired binary task losses from its immutable evaluator. That is an inspectable mechanism difference, not automatically a novel contribution. A carefully scoped replication or extension is a defensible framing.`, 'novelty_audit');
set('main_study',block('main_study').body.replace('60 independent structural template groups','60 intended structurally distinct template groups, requiring independent review').replace('**Submission state:** a draft theory module and tested analysis prototype exist, but no main-study evidence, complete LaTeX manuscript, compiled submission package or submission receipt is present.','**Submission state:** a compiled working LaTeX manuscript and a cleanly rebuilt working source package exist. They are not submission-ready: main-study evidence, independent review, final author approval and a submission receipt are absent.'));
before('product_alignment',[
  md('manuscript_progress',`## Manuscript status — a working paper exists, not a completed study

The **seven-page, two-column LaTeX working draft** contains introduction, related work, method, elementary retention analysis, all four pilot results, the prospective main study, limitations and reproducibility details. Both authors and the University of Birmingham affiliation are included as supplied.

The draft compiled, all pages were visually inspected, and the source package rebuilt in a clean temporary directory. A hash-pinned evidence generator derives its results table from the archived runs. These are document-integrity checks—not peer review, main-study completion or arXiv acceptance.

Every page is marked **“ROHO working draft — not for submission.”** Co-author review should settle the contribution and experimental design before the abstract makes efficacy claims. No consent, endorsement, author approval or submission is inferred from the existence of the draft.`, 'manuscript_status')
]);
set('recommendation',`## Next decision — make the intended comparison measurable

> **HOLD main-scale runs and efficacy claims. Continue only under a prospectively recorded feasibility and benchmark plan.**

1. **Review useful repair generation.** Effective edits are possible, but the latest prompt over-specialized and all evaluated edits regressed on training. Review training-only evidence; decide whether to change the proposer, evidence representation or repair vocabulary. Bundle changes only if causal attribution is not the claim.
2. **Preserve honest stopping rules.** Retain abstentions, rejected edits and their costs. Do not lower gates, force promotion or choose a favorable pilot after seeing outcomes.
3. **Build a structurally distinct benchmark.** Audit task contracts, separately implemented reference solvers, adversarial grading cases and group-disjoint splits. An independent reviewer must verify intended solution structures; different seeds alone are insufficient.
4. **Budget and analyze before the final test.** Measure baseline stability and end-to-end resource use, choose feasible seed/group counts, bind the analysis to the frozen manifest and settle precision. Keep opened pilot tests out of tuning.
5. **Resolve the contribution.** Compare exact mechanisms with the closest work. Add a matched task-time scaling baseline if claiming overall compute efficiency; otherwise explicitly withhold that claim.
6. **Set a product acceptance contract.** Select one actual business workflow, stable promises and reviewable pivots. Report discovery experiments separately from protected release checks.

**Stop criterion:** the main gate comparison cannot be interpreted until directed candidates clear common eligibility and reach both gate mechanisms. An unsuccessful proposal pipeline is a feasibility finding, not a negative result about gate superiority.`);
set('coauthor_questions',block('coauthor_questions').body.replace('Decide whether the next pilot changes representation, proposer, or both; each change needs an explicit protocol.','Review the observed over-specialization and decide whether another prospectively frozen proposer study is justified.').replace('the project tracker records a public repository.','the last recorded project audit found a public repository; visibility has not been rechecked for this HTML refresh.'));
set('reproducibility',block('reproducibility').body.replace('**Latest follow-ups:** the contract-v2 and finite-label archives','**Follow-ups:** the contract-v2, finite-label and staged archives').replace('Current local suite: **52 tests passed**. Finite-label private notebook Version #3 was saved successfully without rerun and the GPU draft session was stopped after archive verification.','**Current verification:** 71 local software tests pass. Archive audits and independent grade reconstruction were rerun for this briefing: 30 original, 90 contract, 120 finite-label and 100 staged episodes—340 recorded episodes in total. The separate regrader shares the public task specification; it does not establish independent benchmark design, full tool replay or trace authenticity.\n\n**Latest preserved run:** staged private notebook Quick Save Version #4 was saved without rerun; the GPU session was recorded stopped after archive verification. This HTML refresh did not launch or change a Kaggle run.').replace('**Tools used:**','**Tools used across the project:**')+`\n\n**Rebuild this briefing:** run the archive audits and local tests, then **node reports/coauthor-executive/update_staged.mjs** and the packaged HTML delivery command documented in REPORT_NOTES.md. The HTML includes narrative, charts, tables and source details in one file; no server, account sign-in or sibling files are required. The raw archives and manuscript remain separate research artifacts.`);

// Preserve every historical section and dataset, except the explicitly extended inventory.
for(const b of previous.manifest.blocks) assert(a.manifest.blocks.some(x=>x.id===b.id));
for(const [id,rows] of Object.entries(previous.snapshot.datasets)) {
  assert.deepEqual(id==='pilot_inventory'?a.snapshot.datasets[id].slice(0,rows.length):a.snapshot.datasets[id],rows);
}
assert.equal(evidence.reduce((n,r)=>n+r.independently_regraded_episodes,0),340);
assert.equal(new Set(a.manifest.blocks.map(b=>b.id)).size,a.manifest.blocks.length);
writeFileSync(resolve(here,'artifact.json'),JSON.stringify(a,null,2)+'\n');
writeFileSync(resolve(here,'refresh-audit.json'),JSON.stringify({checked_at:now,scope:'co-author progress report; not efficacy evidence',pilots:evidence,local_tests:'71 passed',manuscript_archive_hash_verified:true,historical_sections_preserved:true,historical_datasets_preserved:true,blocks:a.manifest.blocks.length,charts:a.manifest.charts.length,tables:a.manifest.tables.length},null,2)+'\n');
console.log(JSON.stringify({audited_pilots:4,regraded_episodes:340,tests:71,blocks:a.manifest.blocks.length,charts:a.manifest.charts.length,tables:a.manifest.tables.length}));
