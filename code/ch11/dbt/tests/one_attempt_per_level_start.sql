-- Every level_start is exactly one attempt.
SELECT (SELECT count(*) FROM {{ ref('level_start') }}) AS starts,
       (SELECT count(*) FROM {{ ref('attempts') }}) AS attempts
WHERE starts <> attempts
