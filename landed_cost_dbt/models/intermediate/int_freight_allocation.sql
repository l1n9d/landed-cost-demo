-- Allocates freight, broker fees and insurance to shipment lines.
-- Freight is calculated on all three bases so the app can compare them;
-- the var `freight_basis` decides which one is booked.
with lines as (
    select
        l.*,
        sum(l.line_volume_cbm) over (partition by l.shipment_id) as shipment_volume_cbm,
        sum(l.line_weight_kg)  over (partition by l.shipment_id) as shipment_weight_kg,
        sum(l.product_cost)    over (partition by l.shipment_id) as shipment_value
    from {{ ref('int_shipment_lines') }} l
),

allocated as (
    select
        lines.line_key,
        lines.shipment_id,
        c.capitalizable_freight * lines.line_volume_cbm / nullif(lines.shipment_volume_cbm, 0) as freight_by_volume,
        c.capitalizable_freight * lines.line_weight_kg  / nullif(lines.shipment_weight_kg, 0)  as freight_by_weight,
        c.capitalizable_freight * lines.product_cost    / nullif(lines.shipment_value, 0)      as freight_by_value,
        c.broker_fee_usd        * lines.product_cost    / nullif(lines.shipment_value, 0)      as broker_fee_allocated,
        c.insurance_usd         * lines.product_cost    / nullif(lines.shipment_value, 0)      as insurance_allocated
    from lines
    join {{ ref('int_shipment_cost_pools') }} c
        on lines.shipment_id = c.shipment_id
)

select
    allocated.*,
    case '{{ var("freight_basis", "volume") }}'
        when 'weight' then freight_by_weight
        when 'value'  then freight_by_value
        else freight_by_volume
    end as freight_allocated
from allocated
