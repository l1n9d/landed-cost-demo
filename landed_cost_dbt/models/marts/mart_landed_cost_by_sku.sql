-- Weighted-average landed unit cost per SKU, broken into its components.
-- (Simplification: a production model would roll this into a FIFO or
-- moving-average inventory ledger.)
select
    sku,
    max(product_name)                                                  as product_name,
    sum(qty_shipped)                                                   as qty_shipped,
    sum(product_cost) / sum(qty_shipped)                               as product_cost_per_unit,
    sum(freight_allocated) / sum(qty_shipped)                          as freight_per_unit,
    sum(duty_allocated + customs_fees_allocated) / sum(qty_shipped)    as duty_and_fees_per_unit,
    sum(broker_fee_allocated + insurance_allocated) / sum(qty_shipped) as broker_and_insurance_per_unit,
    sum(landed_cost_total) / sum(qty_shipped)                          as landed_unit_cost,
    max(std_landed_unit_cost)                                          as std_landed_unit_cost,
    sum(landed_cost_total) / sum(qty_shipped) - max(std_landed_unit_cost) as unit_variance_vs_std,
    sum(landed_cost_total) / sum(product_cost) - 1                     as landed_uplift_pct
from {{ ref('fct_landed_cost_lines') }}
group by sku
