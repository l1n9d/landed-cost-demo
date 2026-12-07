select
    shipment_id,
    po_number,
    container_type,
    ship_date,
    arrival_date,
    freight_vendor,
    customs_broker,
    cast(broker_fee_usd as double)             as broker_fee_usd,
    cast(insurance_usd as double)              as insurance_usd
from {{ ref('shipments') }}
