select
    receipt_id,
    shipment_id,
    sku,
    cast(qty_received as integer)              as qty_received,
    received_date,
    warehouse
from {{ ref('receipts') }}
