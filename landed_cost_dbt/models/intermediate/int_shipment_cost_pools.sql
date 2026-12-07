-- Cost pools per shipment. Only capitalizable freight goes into inventory;
-- abnormal charges such as detention are expensed.
with freight as (
    select
        shipment_id,
        sum(case when is_capitalizable = 1 then amount_usd else 0 end) as capitalizable_freight,
        sum(case when is_capitalizable = 0 then amount_usd else 0 end) as expensed_freight
    from {{ ref('stg_freight_charges') }}
    group by shipment_id
)
select
    s.shipment_id,
    coalesce(f.capitalizable_freight, 0)     as capitalizable_freight,
    coalesce(f.expensed_freight, 0)          as expensed_freight,
    s.broker_fee_usd,
    s.insurance_usd
from {{ ref('stg_shipments') }} s
left join freight f
    on s.shipment_id = f.shipment_id
