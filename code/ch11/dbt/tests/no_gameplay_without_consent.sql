-- No player who declined analytics has gameplay rows in silver.
SELECT install_id FROM {{ ref('level_end') }} WHERE NOT analytics_consent
UNION ALL
SELECT install_id FROM {{ ref('heartbeat') }} WHERE NOT analytics_consent
