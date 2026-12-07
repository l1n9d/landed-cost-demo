-- Margin by SKU and channel using weighted-average landed cost as COGS.
with sales as (
    select
        s.*,
        s.units_sold * s.unit_price_usd                               as gross_sales
    from {{ ref('stg_channel_sales') }} s
)

select
    sales.period,
    sales.channel,
    sales.sku,
    c.product_name,
    sales.units_sold,
    sales.gross_sales,
    sales.gross_sales * (sales.fee_rate + sales.allowance_rate)      as fees_and_deductions,
    sales.gross_sales * (1 - sales.fee_rate - sales.allowance_rate)  as net_sales,
    c.landed_unit_cost,
    sales.units_sold * c.landed_unit_cost                             as cogs,
    sales.gross_sales * (1 - sales.fee_rate - sales.allowance_rate)
      - sales.units_sold * c.landed_unit_cost                         as gross_margin,
    sales.units_sold * sales.fulfillment_cost_per_unit                as fulfillment_cost,
    sales.gross_sales * (1 - sales.fee_rate - sales.allowance_rate)
      - sales.units_sold * c.landed_unit_cost
      - sales.units_sold * sales.fulfillment_cost_per_unit            as contribution_margin,
    sales.fee_rate,
    sales.allowance_rate,
    sales.fulfillment_cost_per_unit
from sales
join {{ ref('mart_landed_cost_by_sku') }} c
    on sales.sku = c.sku
