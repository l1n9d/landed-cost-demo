-- Every shipment's journal entry must balance.
select
    shipment_id,
    sum(debit) - sum(credit) as imbalance
from {{ ref('mart_journal_entries') }}
group by shipment_id
having abs(sum(debit) - sum(credit)) >= 0.01
