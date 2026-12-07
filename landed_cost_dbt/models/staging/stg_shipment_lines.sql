select
    shipment_id,
    po_number,
    cast(po_line as integer)                   as po_line,
    sku,
    cast(qty_shipped as integer)               as qty_shipped
from {{ ref('shipment_lines') }}
