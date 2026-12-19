-- Revenue is the same in silver, in daily gold, and per install.
SELECT s.usd AS silver, d.usd AS daily, i.usd AS installs
FROM (SELECT round(sum(price_usd_gross), 2) AS usd
      FROM {{ ref('purchase') }}) s,
     (SELECT round(sum(gross_usd), 2) AS usd FROM {{ ref('daily') }}) d,
     (SELECT round(sum(gross_usd), 2) AS usd FROM {{ ref('installs') }}) i
WHERE abs(s.usd - d.usd) > 0.01 OR abs(s.usd - i.usd) > 0.01
