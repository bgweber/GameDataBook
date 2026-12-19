-- Daily attempts in gold add up to the consenting attempts in silver.
SELECT (SELECT sum(attempts) FROM {{ ref('daily') }}) AS gold,
       (SELECT count(*) FROM {{ ref('attempts') }}
        WHERE analytics_consent) AS silver
WHERE gold <> silver
