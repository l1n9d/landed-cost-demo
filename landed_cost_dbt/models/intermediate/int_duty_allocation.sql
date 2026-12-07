-- Duty and customs fees are charged on entered (customs) value, so they are
-- allocated by product value within each shipment and tariff classification.
with lines as (
    select
        l.*,
        sum(l.product_cost) over (partition by l.shipment_id, l.hts_code) as hts_group_value
    from {{ ref('int_shipment_lines') }} l
)

select
    lines.line_key,
    e.entry_number,
    e.base_duty_rate,
    e.additional_tariff_rate,
    e.entered_value_usd * lines.product_cost / nullif(lines.hts_group_value, 0) as entered_value_allocated,
    e.duty_paid_usd     * lines.product_cost / nullif(lines.hts_group_value, 0) as duty_allocated,
    e.customs_fees_usd  * lines.product_cost / nullif(lines.hts_group_value, 0) as customs_fees_allocated
from lines
join {{ ref('stg_customs_entry_lines') }} e
    on lines.shipment_id = e.shipment_id
   and lines.hts_code = e.hts_code
