-- Presentation of the audited staged pilot, not experiment generation.
WITH audit AS (
  SELECT json(readfile('results/staged-smoke-audit.json')) AS doc
), stages AS (
  SELECT 1 AS seq, 'Scheduled slots' AS stage,
    json_extract(doc, '$.scheduled_slots') AS count,
    json_extract(doc, '$.scheduled_slots') AS denominator,
    'All recorded, including eight abstentions' AS meaning FROM audit
  UNION ALL
  SELECT 2, 'Valid candidate slots',
    json_extract(doc, '$.distinct_evaluated_candidates'),
    json_extract(doc, '$.scheduled_slots'),
    'Four arm-scoped candidates; two globally unique hashes' FROM audit
  UNION ALL
  SELECT 3, 'Development gate entries',
    json_array_length(json_extract(doc, '$.development_gate_entries')),
    json_extract(doc, '$.scheduled_slots'),
    'Only after common eligibility; development rollouts still occurred' FROM audit
  UNION ALL
  SELECT 4, 'Promoted edits',
    (SELECT sum(json_extract(value, '$.promoted'))
     FROM json_each(json_extract(doc, '$.final_test'))),
    json_extract(doc, '$.scheduled_slots'),
    'Updates to the deployed final harness' FROM audit
)
SELECT stage, count, denominator, meaning FROM stages ORDER BY seq;
