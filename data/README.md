# Data

The notebook expects 12 files in this folder, named `Sales_January_2019.csv` to `Sales_December_2019.csv`.

They are not included in this repository because their licence is not confirmed. The dataset is widely used in online pandas tutorials.

| Column | Meaning |
| --- | --- |
| Order ID | Order number. An order can have several rows |
| Product | Product name |
| Quantity Ordered | Units bought |
| Price Each | Price of one unit in US dollars |
| Order Date | Date and time, as month/day/year |
| Purchase Address | Street, city, state and postcode |

The notebook also creates `sales.db`, a SQLite copy of the clean data. The addresses are reduced to city and state.
