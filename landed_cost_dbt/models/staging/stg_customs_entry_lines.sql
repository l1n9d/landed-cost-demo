select
    entry_number,
    shipment_id,
    cast(hts_code as varchar)                  as hts_code,
    cast(entered_value_usd as double)          as entered_value_usd,
    cast(base_duty_rate as double)             as base_duty_rate,
    cast(additional_tariff_rate as double)     as additional_tariff_rate,
    cast(duty_paid_usd as double)              as duty_paid_usd,
    cast(customs_fees_usd as double)           as customs_fees_usd
from {{ ref('customs_entry_lines') }}
