select
    shipment_id,
    charge_type,
    cast(amount_usd as double)                 as amount_usd,
    case when upper(cast(capitalize as varchar)) in ('Y', 'TRUE', '1') then 1 else 0 end
                                               as is_capitalizable,
    note
from {{ ref('freight_charges') }}
