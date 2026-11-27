-- Final outcomes from the independently reconciled finite-label archive.
SELECT key AS arm,
  CASE key WHEN 'A' THEN 'Fixed H0'
    WHEN 'B' THEN 'Unguided · aggregate · budget 3'
    WHEN 'C' THEN 'Directed · aggregate · budget 3'
    WHEN 'D' THEN 'Directed · task retention · budget 3'
    WHEN 'E' THEN 'Directed · task retention · budget 1' END AS configuration,
  json_extract(value, '$.solved') || ' / ' || json_extract(value, '$.n') AS solved,
  json_extract(value, '$.anchor_regression.lost') || ' / ' ||
    json_extract(value, '$.anchor_regression.previously_solved') AS lost,
  json_extract(value, '$.mean_tokens') AS mean_tokens,
  json_extract(value, '$.search_tokens') AS optimization_tokens,
  CASE json_extract(value, '$.promoted') WHEN 1 THEN 'Yes' ELSE 'No' END AS changed,
  json_extract(value, '$.success') AS success_rate,
  json_extract(value, '$.harness_sha256') AS harness_sha256
FROM json_each(json_extract(json(readfile('results/enum-smoke-audit.json')), '$.final_test'))
ORDER BY key;
