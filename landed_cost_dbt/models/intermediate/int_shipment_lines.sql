-- One row per product line on a shipment, with the drivers used for allocation.
select
    sl.shipment_id || '-' || sl.po_number || '-' || cast(sl.po_line as varchar) as line_key,
    sl.shipment_id,
    sl.po_number,
    sl.po_line,
    sl.sku,
    p.product_name,
    p.hts_code,
    sl.qty_shipped,
    pol.unit_cost_usd,
    sl.qty_shipped * pol.unit_cost_usd       as product_cost,
    sl.qty_shipped * p.unit_weight_kg        as line_weight_kg,
    sl.qty_shipped * p.unit_volume_cbm       as line_volume_cbm
from {{ ref('stg_shipment_lines') }} sl
join {{ ref('stg_purchase_order_lines') }} pol
    on sl.po_number = pol.po_number
   and sl.po_line = pol.po_line
join {{ ref('stg_products') }} p
    on sl.sku = p.sku
