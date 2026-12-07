-- Control check: every allocated cost must tie back to its source invoice or entry.
with allocated as (
    select
        shipment_id,
        sum(freight_by_volume)        as freight_by_volume,
        sum(freight_by_weight)        as freight_by_weight,
        sum(freight_by_value)         as freight_by_value,
        sum(freight_allocated)        as freight,
        sum(broker_fee_allocated)     as broker_fee,
        sum(insurance_allocated)      as insurance,
        sum(duty_allocated)           as duty,
        sum(customs_fees_allocated)   as customs_fees
    from {{ ref('int_landed_cost_lines') }}
    group by shipment_id
),

customs as (
    select
        shipment_id,
        sum(duty_paid_usd)    as duty,
        sum(customs_fees_usd) as customs_fees
    from {{ ref('stg_customs_entry_lines') }}
    group by shipment_id
),

checks as (
    select a.shipment_id, 'Freight (capitalizable)' as cost_type, c.capitalizable_freight as source_amount, a.freight as allocated_amount
    from allocated a join {{ ref('int_shipment_cost_pools') }} c on a.shipment_id = c.shipment_id
    union all
    select a.shipment_id, 'Broker fee', c.broker_fee_usd, a.broker_fee
    from allocated a join {{ ref('int_shipment_cost_pools') }} c on a.shipment_id = c.shipment_id
    union all
    select a.shipment_id, 'Insurance', c.insurance_usd, a.insurance
    from allocated a join {{ ref('int_shipment_cost_pools') }} c on a.shipment_id = c.shipment_id
    union all
    select a.shipment_id, 'Duty and tariffs', cu.duty, a.duty
    from allocated a join customs cu on a.shipment_id = cu.shipment_id
    union all
    select a.shipment_id, 'Customs fees', cu.customs_fees, a.customs_fees
    from allocated a join customs cu on a.shipment_id = cu.shipment_id
)

select
    shipment_id,
    cost_type,
    source_amount,
    allocated_amount,
    allocated_amount - source_amount                                  as difference,
    case when abs(allocated_amount - source_amount) < 0.01 then 'OK' else 'CHECK' end as status
from checks
