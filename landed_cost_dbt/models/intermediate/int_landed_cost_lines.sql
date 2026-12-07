-- Full landed cost per shipment line: product cost plus every capitalizable cost.
select
    l.line_key,
    l.shipment_id,
    l.po_number,
    l.po_line,
    l.sku,
    l.product_name,
    l.hts_code,
    l.qty_shipped,
    l.unit_cost_usd,
    l.product_cost,
    f.freight_by_volume,
    f.freight_by_weight,
    f.freight_by_value,
    f.freight_allocated,
    f.broker_fee_allocated,
    f.insurance_allocated,
    d.entry_number,
    d.base_duty_rate,
    d.additional_tariff_rate,
    d.entered_value_allocated,
    d.duty_allocated,
    d.customs_fees_allocated,
    l.product_cost
      + f.freight_allocated
      + f.broker_fee_allocated
      + f.insurance_allocated
      + d.duty_allocated
      + d.customs_fees_allocated                       as landed_cost_total
from {{ ref('int_shipment_lines') }} l
join {{ ref('int_freight_allocation') }} f
    on l.line_key = f.line_key
join {{ ref('int_duty_allocation') }} d
    on l.line_key = d.line_key
