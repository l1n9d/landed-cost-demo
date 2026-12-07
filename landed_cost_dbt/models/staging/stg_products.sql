select
    sku,
    product_name,
    category,
    cast(hts_code as varchar)                  as hts_code,
    cast(base_duty_rate as double)             as base_duty_rate,
    cast(unit_weight_kg as double)             as unit_weight_kg,
    cast(unit_volume_cbm as double)            as unit_volume_cbm,
    supplier_id,
    cast(std_landed_unit_cost as double)       as std_landed_unit_cost
from {{ ref('products') }}
