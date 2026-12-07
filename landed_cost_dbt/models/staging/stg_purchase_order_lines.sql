select
    po_number,
    cast(po_line as integer)                   as po_line,
    supplier_id,
    sku,
    cast(qty_ordered as integer)               as qty_ordered,
    cast(unit_cost_usd as double)              as unit_cost_usd,
    incoterm,
    po_date
from {{ ref('purchase_order_lines') }}
