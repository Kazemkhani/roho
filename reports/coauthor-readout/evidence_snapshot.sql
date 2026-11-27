-- ROHO co-author report evidence snapshot.
-- Reviewed against results/roho-smoke-results.zip on 2026-09-20.
-- Executable with: sqlite3 :memory: < evidence_snapshot.sql

.headers on
.mode csv

CREATE TEMP TABLE arm_results (
  arm_code TEXT PRIMARY KEY,
  arm_label TEXT NOT NULL,
  test_success_rate REAL NOT NULL,
  solved_count INTEGER NOT NULL,
  test_count INTEGER NOT NULL,
  lost_successes INTEGER NOT NULL,
  previously_solved INTEGER NOT NULL,
  mean_task_tokens REAL NOT NULL,
  search_tokens INTEGER NOT NULL,
  accepted_mutations INTEGER NOT NULL,
  final_harness_hash TEXT NOT NULL
);

INSERT INTO arm_results VALUES
  ('A', 'Fixed H0', 0.6, 3, 5, 0, 3, 602.6, 0,   0, 'be1fcc58d8b42b44a0e24895ba5252eebe3cddee92f68edcd7f5fa658095ae82'),
  ('C', 'Failure-directed · aggregate gate · budget 3', 0.6, 3, 5, 0, 3, 602.6, 918, 0, 'be1fcc58d8b42b44a0e24895ba5252eebe3cddee92f68edcd7f5fa658095ae82'),
  ('D', 'Failure-directed · task gate · budget 3',      0.6, 3, 5, 0, 3, 602.6, 918, 0, 'be1fcc58d8b42b44a0e24895ba5252eebe3cddee92f68edcd7f5fa658095ae82'),
  ('E', 'Failure-directed · task gate · budget 1',      0.6, 3, 5, 0, 3, 602.6, 918, 0, 'be1fcc58d8b42b44a0e24895ba5252eebe3cddee92f68edcd7f5fa658095ae82');

CREATE TEMP TABLE task_results (
  sequence INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL,
  family TEXT NOT NULL,
  success INTEGER NOT NULL,
  termination_reason TEXT NOT NULL,
  steps INTEGER NOT NULL,
  input_tokens INTEGER NOT NULL,
  output_tokens INTEGER NOT NULL,
  tool_errors INTEGER NOT NULL,
  diagnostic TEXT NOT NULL
);

INSERT INTO task_results VALUES
  (1, 'test-0000', 'Filesystem',           0, 'finished',   4, 835, 78, 0, 'Read delta38, then incorrectly wrote 10 and described it as the uppercase result.'),
  (2, 'test-0001', 'Structured retrieval', 1, 'finished',   3, 771, 57, 0, 'Retrieved the required record and returned 518.'),
  (3, 'test-0002', 'Calculation',          1, 'finished',   2, 375, 33, 0, 'Computed and returned 560.'),
  (4, 'test-0003', 'Table query',          1, 'finished',   2, 390, 40, 0, 'Aggregated the requested rows and returned 94.'),
  (5, 'test-0004', 'Multi-tool workflow',  0, 'tool_error', 2, 380, 54, 1, 'Emitted two JSON tool calls in one response; parser failed with Extra data.');

CREATE TEMP TABLE proposal_results (
  arm_code TEXT PRIMARY KEY,
  iteration INTEGER NOT NULL,
  slot INTEGER NOT NULL,
  diagnosis TEXT NOT NULL,
  proposed_change TEXT NOT NULL,
  rejection_reason TEXT NOT NULL
);

INSERT INTO proposal_results VALUES
  ('C', 0, 0, 'unknown', '{"changes":{"agent_harness":{"new_value":{"memory_policy":"last_results"}}},"hypothesis":"Restricts the memory usage for better performance."}', 'invalid_proposal: Empty changes or forbidden component'),
  ('D', 0, 0, 'unknown', '{"changes":{"agent_harness":{"new_value":{"memory_policy":"last_results"}}},"hypothesis":"Restricts the memory usage for better performance."}', 'invalid_proposal: Empty changes or forbidden component'),
  ('E', 0, 0, 'unknown', '{"changes":{"agent_harness":{"new_value":{"memory_policy":"last_results"}}},"hypothesis":"Restricts the memory usage for better performance."}', 'invalid_proposal: Empty changes or forbidden component');

CREATE TEMP TABLE runtime_ledger (
  sequence INTEGER PRIMARY KEY,
  scope TEXT NOT NULL,
  purpose TEXT NOT NULL,
  calls INTEGER NOT NULL,
  input_tokens INTEGER NOT NULL,
  output_tokens INTEGER NOT NULL,
  model_call_seconds REAL NOT NULL
);

INSERT INTO runtime_ledger VALUES
  (1, 'baseline', 'Shared train/development baseline', 26, 5499, 525, 23.7968),
  (2, 'C',        'Diagnosis and proposal search',      2,  869,  49,  2.6020),
  (3, 'D',        'Diagnosis and proposal search',      2,  869,  49,  2.4960),
  (4, 'E',        'Diagnosis and proposal search',      2,  869,  49,  2.5089),
  (5, 'test-A',   'Final test for A',                  13, 2751, 262, 12.2836),
  (6, 'test-C',   'Final test for C',                  13, 2751, 262, 12.1022),
  (7, 'test-D',   'Final test for D',                  13, 2751, 262, 12.2222),
  (8, 'test-E',   'Final test for E',                  13, 2751, 262, 12.4007);

SELECT
  'headline_metrics' AS dataset,
  ROUND(AVG(test_success_rate), 4) AS test_success_rate,
  MAX(test_count) AS test_tasks,
  SUM(accepted_mutations) AS accepted_mutations,
  COUNT(DISTINCT final_harness_hash) AS distinct_final_harnesses,
  MAX(CASE WHEN arm_code <> 'A' THEN search_tokens END) AS search_tokens_per_learned_arm
FROM arm_results;

SELECT *, input_tokens + output_tokens AS total_tokens
FROM task_results
ORDER BY sequence;

SELECT *
FROM proposal_results
ORDER BY arm_code;

SELECT *, input_tokens + output_tokens AS total_tokens
FROM runtime_ledger
ORDER BY sequence;

SELECT
  SUM(calls) AS completed_model_calls,
  SUM(input_tokens + output_tokens) AS total_completed_call_tokens,
  ROUND(SUM(model_call_seconds), 4) AS total_model_call_seconds
FROM runtime_ledger;
