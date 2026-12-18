-- Every distinct event in bronze is one row in silver (Chapter 10's
-- first check), for the events silver has read so far.
{% set events = ['attribution', 'coins_changed', 'heartbeat', 'install',
                 'level_end', 'level_start', 'lives_changed', 'purchase'] %}
{% for ev in events %}
SELECT '{{ ev }}' AS event, b.n AS bronze, s.n AS silver
FROM (SELECT count(DISTINCT event_id) AS n
      FROM read_parquet('{{ var("lake") }}/bronze/{{ ev }}/*/*.parquet',
                        hive_partitioning = true)
      WHERE date <= DATE '{{ var("through") }}') b,
     (SELECT count(*) AS n FROM {{ ref(ev) }}) s
WHERE b.n <> s.n
{% if not loop.last %}UNION ALL{% endif %}
{% endfor %}
