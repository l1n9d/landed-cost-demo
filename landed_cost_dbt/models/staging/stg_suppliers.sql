select supplier_id, supplier_name, city, incoterm
from {{ ref('suppliers') }}
