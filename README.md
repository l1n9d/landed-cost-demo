# Landed cost allocation demo

A small, end-to-end model of a monthly finance task for a product brand that imports
from overseas: allocating freight, duties, tariffs and fees to products, proving the
allocation ties out, and turning it into a journal entry and margin by channel.

> All data is synthetic. Product names, costs, duty rates and tariff rates are
> illustrative only. They are not any company's real figures and not customs advice.

## How it works

```mermaid
flowchart LR
  subgraph S["1. Source documents"]
    PO["Purchase orders and products"]
    FR["Freight invoices"]
    BI["Broker and insurance bills"]
    CE["Customs entries"]
    RC["3PL receipts"]
    SA["Channel sales"]
  end
  PO --> P["2. Cost pools per shipment<br/>capitalize vs. expense"]
  FR --> P
  BI --> P
  CE --> P
  PO --> A["3. Allocate to products<br/>freight by volume, duty and fees by value"]
  P --> A
  A --> L["4. Landed unit cost per SKU<br/>vs. standard"]
  A --> C["Controls: tie-out and receiving shortages"]
  RC --> C
  L --> J["Journal entries"]
  RC --> J
  L --> M["Margin by channel"]
  SA --> M
  L --> T["Tariff what-if"]
  T -.-> M
```

## What it shows

1. **Landed cost by SKU**, split into product cost, freight, duties and fees, and broker and insurance.
2. **Allocation controls**: every allocated dollar ties back to its freight invoice, broker invoice, insurance bill or customs entry.
3. **Receiving exceptions**: units shipped but not received by the 3PL, valued at landed cost.
4. **Tariff scenario**: change the additional tariff rate and see unit cost and margin by channel move.
5. **Channel margin**: gross and contribution margin by SKU across DTC, Walmart, Target and the UK.
6. **Journal entries**: a balanced proposed entry per shipment.

## Accounting treatment (U.S. GAAP)

| Cost | Treatment | Allocation basis |
|---|---|---|
| Supplier cost | Capitalized to inventory | Actual unit cost |
| Ocean freight, drayage, fuel surcharge | Capitalized | Volume by default (`freight_basis` var: volume, weight or value) |
| Detention and similar abnormal charges | Expensed | Not allocated |
| Duty and tariffs | Capitalized | Product value within each shipment and tariff classification, because duty is charged on entered value |
| Customs processing and harbor fees | Capitalized | Product value |
| Broker fees and cargo insurance | Capitalized | Product value |

Units shipped but not received are moved to a claims receivable pending a supplier or
carrier claim, so the inventory balance reflects only what the 3PL actually holds.

## How to run

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python data_gen/generate_data.py   # writes CSV seeds into landed_cost_dbt/seeds/
cd landed_cost_dbt
dbt build --profiles-dir .         # loads seeds, builds models, runs tests
cd ..
streamlit run app/streamlit_app.py
```

Live demo: add your Streamlit Community Cloud link here.

Or run everything at once with `./run_all.sh`.

To book freight on a different basis:

```bash
cd landed_cost_dbt
dbt build --profiles-dir . --vars '{freight_basis: weight}'
```

The database file `landed_cost.duckdb` is created at the project root. The dbt models use
standard SQL (window functions and CTEs), so they move to BigQuery or Snowflake with few changes.

## Project structure

```
data_gen/generate_data.py        synthetic data generator (fixed random seed)
landed_cost_dbt/
  seeds/                         generated CSVs
  models/staging/                typing and cleaning, one model per source
  models/intermediate/           cost pools and allocation logic
  models/marts/                  landed cost, controls, exceptions, margin, journal entries
  tests/                         journal entries balance, allocations reconcile, freight bases tie out
app/
  streamlit_app.py               the demo app
  calcs.py                       scenario and comparison calculations
```

## Tests

Besides standard `unique`, `not_null`, `relationships` and `accepted_values` tests:

- `assert_landed_cost_reconciles_to_sources`: total landed cost equals product cost plus every capitalizable source amount.
- `assert_journal_entries_balance`: every shipment's entry balances.
- `assert_freight_bases_tie_out`: volume, weight and value bases allocate the same total.
- `mart_allocation_controls.status` must be `OK` for every row.

## Simplifications

- One month, three shipments, seven SKUs, one currency (USD).
- COGS uses a weighted-average landed cost from this month's receipts. A production version would use a FIFO or moving-average inventory ledger.
- No returns, foreign exchange, or retailer deduction detail beyond a flat allowance rate.
- Customs fees use simplified rates without the real minimums and caps.

## Next steps for a production version

- Load real freight, broker and customs data from the ERP or a data warehouse on a schedule.
- Roll landed costs into an inventory ledger and update standard costs when tariffs change.
- Track retailer deductions by cause and match them to invoices.
- Optional: extract amounts from freight and broker invoice PDFs with an AI model, with human review before anything posts.

## Two-minute walkthrough

1. **Overview**: "This month's shipments add about 45% on top of supplier cost once freight, duty and fees are in. Actual cost runs above standard because standards assumed a lower tariff."
2. **Landed cost**: "Freight basis matters most for bulky items. The grooming kit's freight per unit changes by almost 40 cents depending on the basis, which is why the basis should be a deliberate, documented policy."
3. **Controls**: "Every allocated dollar ties to its source. Detention is expensed, not capitalized, and two receiving shortages are flagged for claims instead of disappearing into inventory."
4. **Tariff scenario**: "If the additional tariff went from 30% to 50%, monthly COGS rises by about $16,000 at current volumes, and the wholesale channels lose around 5 points of margin."
5. **Journal entries**: "Each shipment produces a balanced entry the team can review and post, which takes manual work out of the close."
