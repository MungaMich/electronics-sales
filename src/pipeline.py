"""Clean the monthly sales files and load them into a SQLite database."""
import sqlite3
from pathlib import Path

import pandas as pd

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

CATEGORY = {
    "iPhone": "Phones", "Google Phone": "Phones", "Vareebadd Phone": "Phones",
    "Macbook Pro Laptop": "Laptops", "ThinkPad Laptop": "Laptops",
    "27in 4K Gaming Monitor": "Screens", "34in Ultrawide Monitor": "Screens",
    "27in FHD Monitor": "Screens", "20in Monitor": "Screens", "Flatscreen TV": "Screens",
    "Apple Airpods Headphones": "Headphones", "Bose SoundSport Headphones": "Headphones",
    "Wired Headphones": "Headphones",
    "Lightning Charging Cable": "Cables and batteries", "USB-C Charging Cable": "Cables and batteries",
    "AA Batteries (4-pack)": "Cables and batteries", "AAA Batteries (4-pack)": "Cables and batteries",
    "LG Washing Machine": "Home appliances", "LG Dryer": "Home appliances",
}


def read_months(folder):
    """Read the 12 monthly files as text, so nothing is changed silently."""
    paths = [Path(folder) / f"Sales_{month}_2019.csv" for month in MONTHS]
    if missing := [p.name for p in paths if not p.exists()]:
        raise FileNotFoundError(f"Missing files: {missing}")
    return pd.concat([pd.read_csv(p, dtype=str) for p in paths], ignore_index=True)


def clean(raw):
    """Return the clean order lines and a log of how many rows each step removed."""
    log = [("Rows in the 12 files", len(raw), 0)]

    def record(step, before, after):
        log.append((step, len(after), len(before) - len(after)))
        return after

    data = record("Remove blank rows", raw, raw.dropna(how="all"))
    data = record("Remove repeated header rows", data, data[data["Order ID"] != "Order ID"])
    data = record("Remove exact duplicate rows", data, data.drop_duplicates())

    # Any value that cannot be converted raises an error instead of disappearing
    place = data["Purchase Address"].str.extract(r"^.+, (?P<city>[^,]+), (?P<state>[A-Z]{2}) \d{5}$")
    if place.isna().any().any():
        raise ValueError("Some addresses do not have the expected form")
    sales = pd.DataFrame({
        "order_id": data["Order ID"].astype(int),
        "ordered_at": pd.to_datetime(data["Order Date"], format="%m/%d/%y %H:%M"),
        "product": data["Product"],
        "category": data["Product"].map(CATEGORY),
        "quantity": data["Quantity Ordered"].astype(int),
        "unit_price": data["Price Each"].astype(float),
        # Portland exists in both Oregon and Maine, so the state is kept
        "city": place["city"] + ", " + place["state"],
    })
    if unknown := sorted(set(sales.loc[sales["category"].isna(), "product"])):
        raise ValueError(f"Products without a category: {unknown}")
    sales = record("Remove orders dated outside 2019", sales, sales[sales["ordered_at"].dt.year == 2019])
    return sales.reset_index(drop=True), pd.DataFrame(log, columns=["Step", "Rows left", "Rows removed"])


def phone_orders(sales):
    """One row for each phone model in each order, with the accessories bought alongside it.

    A few orders contain two phone models, so count distinct orders when adding models together.
    """
    phones = sales.loc[sales["category"] == "Phones", ["order_id", "product"]].drop_duplicates()
    cable = phones["product"].map(lambda p: "Lightning Charging Cable" if p == "iPhone" else "USB-C Charging Cable")
    bought = pd.MultiIndex.from_frame(sales[["order_id", "product"]])
    with_headphones = set(sales.loc[sales["category"] == "Headphones", "order_id"])
    result = pd.DataFrame({
        "order_id": phones["order_id"], "phone": phones["product"],
        "cable": pd.MultiIndex.from_arrays([phones["order_id"], cable]).isin(bought),
        "headphones": phones["order_id"].isin(with_headphones),
    })
    return result.assign(either=result["cable"] | result["headphones"]).reset_index(drop=True)


def dashboard_tables(sales):
    """The five linked tables that the Power BI dashboard loads."""
    days = pd.DataFrame({"date": pd.date_range("2019-01-01", "2019-12-31")})
    days["month"] = days["date"].dt.strftime("%b")
    days["month_number"] = days["date"].dt.month
    days["day_type"] = days["date"].dt.dayofweek.map(lambda d: "Weekend" if d >= 5 else "Weekday")
    orders = sales[["order_id", "ordered_at", "city"]].drop_duplicates()
    yes_no = {True: "Yes", False: "No"}
    phones = phone_orders(sales)
    for column in ["cable", "headphones", "either"]:
        phones[column] = phones[column].map(yes_no)
    return {
        "order_lines": sales[["order_id", "product", "quantity"]].assign(
            revenue=(sales["quantity"] * sales["unit_price"]).round(2)),
        "orders": pd.DataFrame({"order_id": orders["order_id"], "date": orders["ordered_at"].dt.normalize(),
                                "hour": orders["ordered_at"].dt.hour, "city": orders["city"]}),
        "products": sales[["product", "category"]].drop_duplicates().sort_values(["category", "product"]),
        "dates": days,
        "phone_orders": phones,
    }


def app_tables(sales):
    """Summary totals for the web app. No table holds an order number, a date or an address."""
    lines = sales.assign(month=sales["ordered_at"].dt.month, revenue=sales["quantity"] * sales["unit_price"])
    orders = lines.groupby("order_id").agg(
        month=("month", "first"), city=("city", "first"), hour=("ordered_at", lambda t: t.iloc[0].hour),
        weekend=("ordered_at", lambda t: t.iloc[0].dayofweek >= 5), units=("quantity", "sum"), value=("revenue", "sum"))

    measures = {"orders": ("value", "size"), "units": ("units", "sum"), "revenue": ("value", "sum"),
                "order_sd": ("value", "std")}
    months = pd.concat([orders.groupby(["month", "city"]).agg(**measures).reset_index(),
                        orders.groupby("month").agg(**measures).reset_index().assign(city="All cities")])

    # Month 0 holds the whole year, because orders cannot be added up across categories
    yearly = pd.concat([lines, lines.assign(month=0)])
    categories = yearly.groupby(["month", "category"]).agg(
        revenue=("revenue", "sum"), orders=("order_id", "nunique")).reset_index()
    totals = yearly.groupby("month")["order_id"].nunique().rename("all_orders")
    categories = categories.merge(totals, on="month")
    products = yearly.groupby(["month", "category", "product"]).agg(
        units=("quantity", "sum"), revenue=("revenue", "sum")).reset_index()

    phones = phone_orders(sales)
    flags = ["cable", "headphones", "either"]
    by_phone = phones.groupby("phone").agg(orders=("order_id", "size"), **{f: (f, "sum") for f in flags}).reset_index()
    each_order = phones.groupby("order_id")[flags].any()
    everyone = pd.DataFrame([{"phone": "All phones", "orders": len(each_order), **each_order.sum()}])

    hours = orders.groupby(["month", "weekend", "hour"]).size().unstack(fill_value=0).stack().rename("orders").reset_index()
    days = pd.DataFrame({"day": pd.date_range("2019-01-01", "2019-12-31")})
    days = days.groupby([days["day"].dt.month.rename("month"), (days["day"].dt.dayofweek >= 5).rename("weekend")])
    hours = hours.merge(days.size().rename("days").reset_index(), on=["month", "weekend"])
    return {"months": months.round(2), "categories": categories.round(2), "products": products.round(2),
            "phones": pd.concat([by_phone, everyone]), "hours": hours}


def build_database(sales, path=":memory:"):
    """Store orders, order lines and products in three linked tables."""
    connection = sqlite3.connect(path)
    connection.executescript("""
        DROP TABLE IF EXISTS order_lines; DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS products;
        CREATE TABLE products (product TEXT PRIMARY KEY, category TEXT NOT NULL);
        CREATE TABLE orders (order_id INTEGER PRIMARY KEY, ordered_at TEXT NOT NULL, city TEXT NOT NULL);
        CREATE TABLE order_lines (
            order_id INTEGER NOT NULL REFERENCES orders, product TEXT NOT NULL REFERENCES products,
            quantity INTEGER NOT NULL CHECK (quantity > 0), unit_price REAL NOT NULL CHECK (unit_price > 0));
        CREATE INDEX lines_by_order ON order_lines (order_id);
    """)
    orders = sales[["order_id", "ordered_at", "city"]].drop_duplicates()
    orders = orders.assign(ordered_at=orders["ordered_at"].dt.strftime("%Y-%m-%d %H:%M"))
    sales[["product", "category"]].drop_duplicates().to_sql("products", connection, if_exists="append", index=False)
    orders.to_sql("orders", connection, if_exists="append", index=False)
    sales[["order_id", "product", "quantity", "unit_price"]].to_sql(
        "order_lines", connection, if_exists="append", index=False)
    connection.commit()
    return connection


def run_sql(connection, path):
    """Run one query file and return the result as a table."""
    return pd.read_sql_query(Path(path).read_text(), connection)
