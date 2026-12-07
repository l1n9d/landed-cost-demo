-- Whichever basis is used, total freight allocated per shipment must be the same.
select shipment_id
from {{ ref('int_freight_allocation') }}
group by shipment_id
having abs(sum(freight_by_volume) - sum(freight_by_weight)) >= 0.01
    or abs(sum(freight_by_volume) - sum(freight_by_value)) >= 0.01
