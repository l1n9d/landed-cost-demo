-- Proposed journal entry per shipment. Received units go to inventory;
-- short units go to a claims receivable pending investigation; abnormal
-- freight (detention) is expensed.
with lines as (
    select
        shipment_id,
        sum(qty_received * landed_unit_cost)                          as inventory_value,
        sum(case when qty_short > 0 then qty_short * landed_unit_cost else 0 end) as shortage_value,
        sum(product_cost)                                             as product_cost,
        sum(freight_allocated)                                        as capitalized_freight,
        sum(duty_allocated + customs_fees_allocated)                  as duty_and_fees,
        sum(broker_fee_allocated)                                     as broker_fee,
        sum(insurance_allocated)                                      as insurance
    from {{ ref('fct_landed_cost_lines') }}
    group by shipment_id
),

je as (
    select l.shipment_id, 1 as line_no, 'Inventory' as account,
           l.inventory_value as debit, 0.0 as credit, 'Landed cost of units received' as memo
    from lines l
    union all
    select l.shipment_id, 2, 'Claims receivable (shortages)', l.shortage_value, 0.0,
           'Units shipped but not received; pending supplier or carrier claim'
    from lines l where l.shortage_value > 0
    union all
    select c.shipment_id, 3, 'Freight expense (detention)', c.expensed_freight, 0.0,
           'Abnormal freight charge, expensed rather than capitalized'
    from {{ ref('int_shipment_cost_pools') }} c where c.expensed_freight > 0
    union all
    select l.shipment_id, 4, 'Accounts payable (supplier)', 0.0, l.product_cost, 'Supplier invoice'
    from lines l
    union all
    select l.shipment_id, 5, 'Accrued freight', 0.0, l.capitalized_freight + c.expensed_freight,
           'Freight vendor invoice, all charges'
    from lines l join {{ ref('int_shipment_cost_pools') }} c on l.shipment_id = c.shipment_id
    union all
    select l.shipment_id, 6, 'Accrued duties and customs fees', 0.0, l.duty_and_fees, 'Customs entry'
    from lines l
    union all
    select l.shipment_id, 7, 'Accrued broker fees', 0.0, l.broker_fee, 'Customs broker invoice'
    from lines l
    union all
    select l.shipment_id, 8, 'Accrued insurance', 0.0, l.insurance, 'Cargo insurance'
    from lines l
)

select shipment_id, line_no, account, debit, credit, memo
from je
