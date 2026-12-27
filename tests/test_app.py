"""Checks the summary totals and runs the web app without a browser."""
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pipeline
from test_pipeline import MESSY, ROWS, frame

DATA = {p.stem: pd.read_csv(p) for p in (ROOT / "app" / "data").glob("*.csv")}


def open_app():
    return AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=30).run()


def test_opening_numbers():
    app = open_app()
    assert not app.exception
    assert [m.value for m in app.metric] == ["$34.46m", "178,406", "$193", "208,771", "$57,131", "0.17%"]


@pytest.mark.parametrize("city", sorted(set(DATA["months"].city)))
def test_every_city_works(city):
    app = open_app()
    app.selectbox[0].set_value(city).run()
    assert not app.exception
    assert app.metric[1].value == f"{DATA['months'].query('city == @city').orders.sum():,}"


@pytest.mark.parametrize("period", ["Whole year", "Jan", "Dec"])
def test_periods_work(period):
    app = open_app()
    app.selectbox(key="product_period").set_value(period)
    app.selectbox(key="time_period").set_value(period).run()
    assert not app.exception


def test_slider_scales_the_gain():
    app = open_app()
    app.slider[0].set_value(0).run()
    assert app.metric[4].value == "$0"
    app.slider[0].set_value(10).run()
    assert app.metric[4].value == "$114,262"


def test_totals_agree_across_tables():
    months = DATA["months"]
    everywhere = months[months.city == "All cities"]
    assert months[months.city != "All cities"].orders.sum() == everywhere.orders.sum() == DATA["hours"].orders.sum()
    for name in ["categories", "products"]:
        table = DATA[name]
        assert table[table.month == 0].revenue.sum() == pytest.approx(everywhere.revenue.sum(), abs=1)
        assert table[table.month > 0].revenue.sum() == pytest.approx(everywhere.revenue.sum(), abs=1)


def test_no_table_holds_individual_orders():
    for table in DATA.values():
        assert not {"order_id", "ordered_at", "date", "address"} & set(table.columns)


def test_summary_totals_by_hand():
    tables = pipeline.app_tables(pipeline.clean(frame(ROWS + MESSY))[0])
    assert tables["months"].query("city == 'All cities'").orders.tolist() == [1, 2]
    assert tables["phones"].set_index("phone").loc["All phones", ["orders", "cable", "either"]].tolist() == [2, 1, 1]
    assert len(tables["hours"].query("month == 1 and weekend")) == tables["hours"].hour.nunique()
