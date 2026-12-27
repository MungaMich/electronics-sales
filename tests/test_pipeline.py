"""Checks on the cleaning steps, database and queries, using small made-up files."""
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pipeline

COLUMNS = ["Order ID", "Product", "Quantity Ordered", "Price Each", "Order Date", "Purchase Address"]
OREGON, MAINE = "1 Main St, Portland, OR 97035", "1 Main St, Portland, ME 04101"
ROWS = [
    ["1", "iPhone", "1", "700", "01/05/19 10:00", OREGON],
    ["1", "Lightning Charging Cable", "2", "14.95", "01/05/19 10:00", OREGON],
    ["2", "Google Phone", "1", "600", "02/03/19 12:30", MAINE],
    ["2", "Lightning Charging Cable", "1", "14.95", "02/03/19 12:30", MAINE],
    ["3", "Wired Headphones", "1", "11.99", "02/04/19 19:00", OREGON],
]
MESSY = [ROWS[0], [None] * 6, COLUMNS, ["4", "iPhone", "1", "700", "01/01/20 00:10", OREGON]]


def frame(rows):
    return pd.DataFrame(rows, columns=COLUMNS, dtype=object)


@pytest.fixture
def sales():
    return pipeline.clean(frame(ROWS + MESSY))[0]


def test_each_kind_of_bad_row_is_removed_once():
    cleaned, log = pipeline.clean(frame(ROWS + MESSY))
    assert len(cleaned) == len(ROWS)
    assert log["Rows removed"].tolist() == [0, 1, 1, 1, 1]


def test_portland_is_split_by_state(sales):
    assert set(sales.city) == {"Portland, OR", "Portland, ME"}


@pytest.mark.parametrize("column, value", [(1, "Mystery item"), (2, "two"), (4, "2019-01-05"), (5, "No address")])
def test_unexpected_values_raise_an_error(column, value):
    bad = list(ROWS[0])
    bad[column] = value
    with pytest.raises(ValueError):
        pipeline.clean(frame([bad]))


def test_database_keeps_all_revenue(sales):
    db = pipeline.build_database(sales)
    assert db.execute("SELECT SUM(quantity * unit_price) FROM order_lines").fetchone()[0] == pytest.approx(1356.84)
    assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 3


def test_monthly_query(sales):
    result = pipeline.run_sql(pipeline.build_database(sales), ROOT / "sql/1_monthly_revenue.sql")
    assert result.month.tolist() == [1, 2] and result.orders.tolist() == [1, 2]
    assert result.average_order.tolist() == pytest.approx([729.90, 313.47])


def test_cable_must_match_the_phone(sales):
    result = pipeline.run_sql(pipeline.build_database(sales), ROOT / "sql/3_phone_add_ons.sql").set_index("phone")
    assert result.loc["iPhone", "with_cable"] == 1
    assert result.loc["Google Phone", "with_cable"] == 0


@pytest.mark.parametrize("path", sorted((ROOT / "sql").glob("*.sql")), ids=lambda p: p.stem)
def test_every_query_runs(sales, path):
    assert len(pipeline.run_sql(pipeline.build_database(sales), path)) > 0


def test_missing_month_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError, match="January"):
        pipeline.read_months(tmp_path)


def test_phone_orders_agree_with_the_query(sales):
    query = pipeline.run_sql(pipeline.build_database(sales), ROOT / "sql/3_phone_add_ons.sql").set_index("phone")
    table = pipeline.phone_orders(sales).groupby("phone")[["cable", "headphones", "either"]].sum()
    assert (table.loc[query.index].to_numpy() == query[["with_cable", "with_headphones", "with_either"]].to_numpy()).all()


def test_dashboard_tables_link_without_gaps(sales):
    t = pipeline.dashboard_tables(sales)
    assert t["orders"].order_id.is_unique and t["products"]["product"].is_unique and t["dates"].date.is_unique
    assert set(t["order_lines"].order_id) == set(t["orders"].order_id)
    assert set(t["phone_orders"].order_id) <= set(t["orders"].order_id)
    assert set(t["order_lines"]["product"]) <= set(t["products"]["product"])
    assert t["orders"].date.isin(t["dates"].date).all()
    assert t["order_lines"].revenue.sum() == pytest.approx(1356.84)
