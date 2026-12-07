-- Units shipped versus units received by the 3PL, valued at landed cost.
select
    shipment_id,
    sku,
    product_name,
    qty_shipped,
    qty_received,
    qty_short,
    qty_short * landed_unit_cost                                      as shortage_value,
    case
        when qty_short = 0 then 'Matched'
        when qty_short > 0 then 'Short: file supplier or carrier claim'
        else 'Over-received: confirm with 3PL'
    end                                                               as status
from {{ ref('fct_landed_cost_lines') }}
