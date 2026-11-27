-- Descriptive inventory, not a pooled efficacy estimate or matched ablation.
WITH original AS (
  SELECT json(readfile('reports/coauthor-executive/original-smoke-audit.json')) AS doc
), followups AS (
  SELECT 2 AS ord, '22 Sep · contract-v2' AS pilot,
    json(readfile('results/contract-smoke-audit.json')) AS doc,
    'Unsupported classifier label' AS bottleneck
  UNION ALL
  SELECT 3, '22 Sep · finite-label',
    json(readfile('results/enum-smoke-audit.json')),
    'Masks, costs and ineffective edits'
), inventory AS (
  SELECT 1 AS "order", '20 Sep · original' AS pilot, '5 / 5 / 5' AS split,
    'A C D E' AS arms, '0 / 3' AS valid, 0 AS directed_gate,
    json_extract(doc, '$.accepted_mutations') AS promotions,
    json_extract(doc, '$.test_successes_per_arm') || ' / ' ||
      json_extract(doc, '$.test_tasks_per_arm') || ' each' AS final,
    json_extract(doc, '$.completed_tokens') AS tokens,
    json_extract(doc, '$.completed_calls') AS calls,
    json_extract(doc, '$.episodes') AS episodes,
    'Nested proposal schema' AS bottleneck FROM original
  UNION ALL
  SELECT ord, pilot, '5 / 5 / 10', 'A B C D E',
    json_extract(doc, '$.distinct_evaluated_candidates') || ' / ' ||
      json_extract(doc, '$.scheduled_slots'),
    json_array_length(json_extract(doc, '$.directed_development_gate_entries')),
    (SELECT sum(json_extract(value, '$.promoted')) FROM json_each(json_extract(doc, '$.final_test'))),
    json_extract(doc, '$.final_test.A.solved') || ' / ' ||
      json_extract(doc, '$.final_test.A.n') || ' each',
    json_extract(doc, '$.completed_call_tokens'),
    json_extract(doc, '$.completed_model_calls'),
    json_extract(doc, '$.episodes'), bottleneck FROM followups
)
SELECT * FROM inventory ORDER BY "order";
