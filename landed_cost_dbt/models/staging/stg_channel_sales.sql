select
    cast(period as varchar)                    as period,
    sku,
    channel,
    cast(units_sold as integer)                as units_sold,
    cast(unit_price_usd as double)             as unit_price_usd,
    cast(fee_rate as double)                   as fee_rate,
    cast(allowance_rate as double)             as allowance_rate,
    cast(fulfillment_cost_per_unit as double)  as fulfillment_cost_per_unit
from {{ ref('channel_sales') }}
