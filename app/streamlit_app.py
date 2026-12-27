"""Electronics sales dashboard: four questions a sales manager might ask."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#8a8983"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PERIODS = ["Whole year", *MONTHS]

st.set_page_config(page_title="Electronics sales dashboard", page_icon="🛒", layout="centered")


@st.cache_data
def load():
    return {p.stem: pd.read_csv(p) for p in DATA.glob("*.csv")}


def show(figure, height=340, **layout):
    figure.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0),
                         legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0), **layout)
    st.plotly_chart(figure)


data = load()

st.title("Electronics sales dashboard")
st.write("One year of orders from an online electronics store, organised around four questions.")
st.info(
    "This is a practice dataset that appears to be simulated: prices never change, and Christmas Day looks like any "
    "other December day. The dashboard shows method and does not describe a real store."
)

overview, products_tab, phones_tab, times_tab = st.tabs(
    ["What drives revenue?", "What earns the money?", "Do phone buyers add extras?", "Where and when?"])

with overview:
    cities = data["months"].loc[data["months"]["month"] == 1].sort_values("orders", ascending=False)["city"]
    city = st.selectbox("City", cities)
    months = data["months"][data["months"]["city"] == city].sort_values("month")
    revenue, orders = months["revenue"].sum(), months["orders"].sum()

    columns = st.columns(4)
    columns[0].metric("Revenue", f"${revenue / 1e6:.2f}m")
    columns[1].metric("Orders", f"{orders:,}")
    columns[2].metric("Average order", f"${revenue / orders:.0f}")
    columns[3].metric("Units sold", f"{months['units'].sum():,}")

    st.subheader("Revenue by month")
    figure = go.Figure(go.Bar(x=MONTHS, y=months["revenue"], marker_color=BLUE,
                              hovertemplate="%{x}: $%{y:,.0f}<extra></extra>"))
    show(figure, 280, yaxis=dict(title="Revenue ($)"))

    st.subheader("Average order by month")
    average = months["revenue"] / months["orders"]
    margin = 1.96 * months["order_sd"] / np.sqrt(months["orders"])
    figure = go.Figure(go.Scatter(
        x=MONTHS, y=average, mode="markers", marker=dict(color=BLUE, size=9),
        error_y=dict(type="data", array=margin, color=GREY, thickness=1.5, width=5), customdata=margin,
        hovertemplate="%{x}: $%{y:.0f}, give or take $%{customdata:.0f}<extra></extra>"))
    show(figure, 260, yaxis=dict(title="Average order ($)", rangemode="tozero"))

    best, worst = months.loc[months["revenue"].idxmax()], months.loc[months["revenue"].idxmin()]
    st.write(
        f"**{MONTHS[int(best.month) - 1]}** earned {best.revenue / worst.revenue:.1f} times as much as "
        f"**{MONTHS[int(worst.month) - 1]}**, with {best.orders / worst.orders:.1f} times as many orders. "
        "Revenue follows the number of orders, so stock and staff should be planned around order numbers."
    )
    st.caption("Bars on the second chart are 95% intervals.")

with products_tab:
    period = st.selectbox("Period", PERIODS, key="product_period")
    month = PERIODS.index(period)
    mix = data["categories"][data["categories"]["month"] == month].copy()
    mix["revenue_share"] = mix["revenue"] / mix["revenue"].sum() * 100
    mix["order_share"] = mix["orders"] / mix["all_orders"] * 100
    mix = mix.sort_values("revenue")

    st.subheader("Share of revenue and share of orders")
    figure = go.Figure()
    for column, name, color in [("order_share", "Share of orders", GREY), ("revenue_share", "Share of revenue", BLUE)]:
        figure.add_bar(y=mix["category"], x=mix[column], name=name, orientation="h", marker_color=color,
                       hovertemplate="%{y}: %{x:.1f}%<extra>" + name + "</extra>")
    show(figure, 380, xaxis=dict(title="Share (%)"), legend_traceorder="reversed")

    big = mix[mix["category"].isin(["Laptops", "Phones", "Screens"])]["revenue_share"].sum()
    st.write(
        f"Laptops, phones and screens bring in **{big:.0f}%** of revenue. Cables and batteries are in "
        f"**{mix.set_index('category').loc['Cables and batteries', 'order_share']:.0f}%** of orders but bring in only "
        f"**{mix.set_index('category').loc['Cables and batteries', 'revenue_share']:.0f}%** of revenue."
    )
    st.caption("Shares of orders add up to more than 100%, because one order can hold several categories.")

    with st.expander("See every product"):
        table = data["products"][data["products"]["month"] == month].sort_values("revenue", ascending=False)
        st.dataframe(
            pd.DataFrame({"Product": table["product"], "Category": table["category"], "Units": table["units"],
                          "Revenue": table["revenue"], "Share of revenue": table["revenue"] / table["revenue"].sum() * 100}),
            hide_index=True,
            column_config={"Revenue": st.column_config.NumberColumn(format="$%,.0f"),
                           "Share of revenue": st.column_config.NumberColumn(format="%.1f%%")},
        )

with phones_tab:
    phones = data["phones"].set_index("phone")
    total = phones.loc["All phones"]
    st.subheader("Phone orders that include an accessory")
    figure = go.Figure()
    for column, name, color in [("cable", "Matching cable", GREY), ("headphones", "Headphones", ORANGE),
                                ("either", "Either", BLUE)]:
        share = phones[column] / phones["orders"] * 100
        figure.add_bar(x=phones.index, y=share, name=name, marker_color=color, text=share.map("{:.0f}%".format),
                       textposition="outside", cliponaxis=False,
                       hovertemplate="%{x}: %{y:.1f}%<extra>" + name + "</extra>")
    show(figure, 320, yaxis=dict(title="Share of phone orders (%)", range=[0, 35]))
    st.write(f"**{1 - total.either / total.orders:.0%}** of the {int(total.orders):,} phone orders include neither.")

    st.subheader("What if more phone buyers added headphones?")
    extra = st.slider("Extra phone orders that add headphones, in every 100", 0, 20, 5)
    headphones = data["products"].query("month == 0 and category == 'Headphones'")
    price = headphones["revenue"].sum() / headphones["units"].sum()
    gain = extra / 100 * total.orders * price
    year = data["categories"].query("month == 0")["revenue"].sum()
    left, right = st.columns(2)
    left.metric("Extra revenue a year", f"${gain:,.0f}")
    right.metric("Share of yearly revenue", f"{gain / year:.2%}")
    st.write(
        "The slider is an assumption, not a forecast. Even a large increase adds little, so this is worth a cheap "
        "randomised test at the checkout, and not a strategy."
    )
    st.caption(f"Uses the average price of headphones sold, ${price:.0f}.")

with times_tab:
    period = st.selectbox("Period", PERIODS, key="time_period")
    month = PERIODS.index(period)
    hours = data["hours"] if month == 0 else data["hours"][data["hours"]["month"] == month]
    st.subheader("Orders through the day")
    hourly = hours.groupby(["weekend", "hour"])[["orders", "days"]].sum()
    figure = go.Figure()
    for weekend, name, color, dash in [(False, "Weekday", BLUE, "solid"), (True, "Weekend", ORANGE, "dash")]:
        line = hourly.loc[weekend]
        figure.add_scatter(x=line.index, y=line["orders"] / line["days"], mode="lines", name=name,
                           line=dict(color=color, width=2.5, dash=dash),
                           hovertemplate="%{x}:00 to %{x}:59: %{y:.1f} orders<extra>" + name + "</extra>")
    show(figure, 300, xaxis=dict(title="Hour of the day", dtick=3),
         yaxis=dict(title="Orders on an average day", rangemode="tozero"))
    st.write("This shows when people already buy. It does not show when an advert would change what they do.")

    st.subheader("Orders by city")
    places = data["months"][data["months"]["city"] != "All cities"]
    places = places if month == 0 else places[places["month"] == month]
    places = places.groupby("city")[["orders", "revenue"]].sum().sort_values("orders")
    figure = go.Figure(go.Bar(
        x=places["orders"], y=places.index, orientation="h", marker_color=BLUE,
        customdata=places["revenue"] / places["orders"],
        hovertemplate="%{y}: %{x:,} orders, average $%{customdata:.0f}<extra></extra>"))
    show(figure, 340, xaxis=dict(title="Orders"))
    st.caption("There are no population or customer counts, so this cannot show how well a city performs for its size.")

st.divider()
st.caption(
    "Data: a practice dataset widely used in online tutorials. Its original source and licence are not confirmed, so the "
    "app holds summary totals only and no individual orders."
)
