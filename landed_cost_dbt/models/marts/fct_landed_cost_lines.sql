-- Landed cost per shipment line, with receipts and variance against standard cost.
select
    lc.*,
    lc.landed_cost_total / nullif(lc.qty_shipped, 0)                 as landed_unit_cost,
    p.std_landed_unit_cost,
    lc.landed_cost_total / nullif(lc.qty_shipped, 0)
      - p.std_landed_unit_cost                                       as unit_variance_vs_std,
    coalesce(r.qty_received, 0)                                      as qty_received,
    lc.qty_shipped - coalesce(r.qty_received, 0)                     as qty_short
from {{ ref('int_landed_cost_lines') }} lc
join {{ ref('stg_products') }} p
    on lc.sku = p.sku
left join {{ ref('stg_receipts') }} r
    on lc.shipment_id = r.shipment_id
   and lc.sku = r.sku
