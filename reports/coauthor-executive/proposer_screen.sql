-- Presentation only. Input is the independently audited immutable GPU archive.
WITH audit AS (
  SELECT json(readfile('results/proposer-screen-audit.json')) AS doc
), baseline AS (
  SELECT 0 AS ord, 'H0' AS label, 'Fixed 1.5B executor' AS proposer,
    'Baseline' AS status, '—' AS slot,
    CAST(round(json_extract(doc,'$.summary.baseline.success') *
      json_extract(doc,'$.summary.baseline.n')) AS INTEGER) AS solved,
    json_extract(doc,'$.summary.baseline.n') AS n,
    0 AS lost, 6 AS previously_solved,
    json_extract(doc,'$.summary.baseline.mean_tokens') AS mean_tokens,
    'Reference' AS decision, 'No edit' AS component
  FROM audit
), candidates AS (
  SELECT s.key+1 AS ord,
    CASE json_extract(s.value,'$.configuration') WHEN 'propose-small' THEN 'S' ELSE 'L' END ||
      json_extract(s.value,'$.slot') AS label,
    CASE json_extract(s.value,'$.configuration') WHEN 'propose-small'
      THEN '1.5B · float32' ELSE '7B · NF4' END AS proposer,
    CASE json_extract(s.value,'$.status') WHEN 'valid' THEN 'Evaluated' ELSE 'Abstained' END AS status,
    CAST(json_extract(s.value,'$.slot') AS TEXT) AS slot,
    CAST(round(json_extract(c.value,'$.training.success') *
      json_extract(c.value,'$.training.n')) AS INTEGER) AS solved,
    json_extract(c.value,'$.training.n') AS n,
    json_extract(c.value,'$.training_losses.lost') AS lost,
    json_extract(c.value,'$.training_losses.previously_solved') AS previously_solved,
    json_extract(c.value,'$.training.mean_tokens') AS mean_tokens,
    CASE json_extract(s.value,'$.status') WHEN 'valid'
      THEN 'Training regression' ELSE 'No candidate' END AS decision,
    CASE json_extract(s.value,'$.status') WHEN 'valid'
      THEN 'System prompt' ELSE 'None' END AS component
  FROM audit, json_each(doc,'$.slots') s
  LEFT JOIN json_each(doc,'$.summary.candidate_results') c
    ON json_extract(s.value,'$.configuration') = json_extract(c.value,'$.configuration')
    AND json_extract(s.value,'$.slot') = json_extract(c.value,'$.slot')
), all_rows AS (
  SELECT * FROM baseline UNION ALL SELECT * FROM candidates
)
SELECT *, CASE WHEN solved IS NULL THEN 'Not evaluated' ELSE solved || ' / ' || n END AS success_display,
  CASE WHEN lost IS NULL THEN 'Not evaluated' ELSE lost || ' / ' || previously_solved END AS losses_display
FROM all_rows ORDER BY ord;
