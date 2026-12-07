-- Total landed cost must equal product cost plus every capitalizable source amount.
with landed as (
    select sum(landed_cost_total) as total from {{ ref('int_landed_cost_lines') }}
),
sources as (
    select
        (select sum(product_cost) from {{ ref('int_shipment_lines') }})
      + (select sum(capitalizable_freight + broker_fee_usd + insurance_usd) from {{ ref('int_shipment_cost_pools') }})
      + (select sum(duty_paid_usd + customs_fees_usd) from {{ ref('stg_customs_entry_lines') }})
        as total
)
select landed.total as landed_total, sources.total as source_total
from landed, sources
where abs(landed.total - sources.total) >= 0.01
