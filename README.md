# What drives sales at an online electronics store?

**Sales follow the number of orders, not the size of each order.** December earned 2.5 times as much as January because it had 2.6 times as many orders. The average order stayed near $193 all year.

![Monthly revenue beside average order value](images/monthly_revenue.png)

> **Practice data.** This dataset is widely used in online tutorials, and it appears to be simulated: prices never change, and Christmas Day looks like any other December day. The project demonstrates method and does not describe a real store.

## The dashboard

**[Open the live dashboard](https://electronics-sales-dashboard.streamlit.app/)**

Four tabs answer one question each: what drives revenue, what earns the money, whether phone buyers add extras, and where and when people buy. A slider shows what would happen if more phone buyers added headphones.

![The web dashboard showing yearly revenue, orders and average order value](images/app.png)

## What I did

- Combined 12 monthly files (186,850 rows) and logged every row removed: blanks, repeated headers, exact duplicates and orders dated outside 2019.
- Loaded the clean data into a SQLite database with three linked tables.
- Answered five business questions with SQL, then checked and charted the results in Python.
- Tested whether the data behaves like a real store before trusting the answers.

## Results

- **What earns the money:** laptops, phones and screens bring in 84% of the $34.5 million revenue from 29% of orders.
- **What to test:** 74% of phone orders include no matching cable or headphones. Adding headphones to 5 in every 100 more phone orders would bring about $57,000 a year, or 0.2% of revenue, so this is a small win.
- **Cities:** San Francisco sells the most because it places the most orders. Average order value is about the same everywhere.
- **Timing:** orders peak around noon and 7 pm. This shows when people buy, not when an advert would work.

## Limits

There are no costs, customer identifiers or population figures, so the project cannot cover profit, repeat buying or how well a city performs for its size.

## Run it yourself

Tested with Python 3.13.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
streamlit run app/streamlit_app.py
jupyter notebook notebooks/electronics_sales.ipynb
```

The dashboard and the tests run as they are. The notebook needs the 12 monthly files: see [data/README.md](data/README.md).

## Files

| Path | Contents |
| --- | --- |
| `notebooks/electronics_sales.ipynb` | The full analysis with explanations |
| `src/pipeline.py` | Cleaning steps and database |
| `sql/` | One query for each business question |
| `src/build_app_data.py` | Writes the summary totals the dashboard reads |
| `app/streamlit_app.py` | The web dashboard |
| `src/build_dashboard_data.py`, `dashboard/` | Optional export and theme for Power BI |
| `tests/` | Checks on the cleaning, the database and the queries |

## Licence and data

The code is under the [MIT licence](LICENSE). The licence does not cover the data. The original source and licence of the sales files are not confirmed, so the files are not included here, and `app/data/` holds summary totals only.
