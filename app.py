import altair as alt, pandas as pd, streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    o = pd.read_parquet("data/orders.parquet")
    s = pd.read_parquet("data/store_nights.parquet")
    for d, col in ((o, "day"), (s, "night")):
        d[col] = pd.to_datetime(d[col]).dt.date
    return o, s

o, s = load()
st.title("🌙 Zippto Night Owl")
st.markdown("#### Are late-night orders making or losing money?")
st.caption("Cleaned, delivered orders from 28 Sep to 22 Nov 2026 (IST). Night = 00:00 to 04:00.")

st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(o.city.unique()), sorted(o.city.unique()))
grp = st.sidebar.selectbox("Experiment group", ["All", "control", "free_delivery"])
first, last = o.day.min(), o.day.max()
start = st.sidebar.date_input("From", first, min_value=first, max_value=last)
end = st.sidebar.date_input("To", last, min_value=first, max_value=last)

f = o[o.city.isin(cities) & o.day.between(start, end)]
if grp != "All":
    f = f[f.grp == grp]
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()
f = f.assign(cm=f.net_revenue - f.rider_cost - 7)   # 7 = packaging per order
nights = s[s.city.isin(cities) & s.night.between(start, end)]

def chart(series, x, y, line=False, signed=False):
    # Altair charts stay still when you scroll (no zoom or pan)
    d = series.rename(y).rename_axis(x).reset_index()
    kind = "T" if line else "N" if x == "City" else "O"
    if line:
        d[x] = pd.to_datetime(d[x])
    base = alt.Chart(d).encode(
        x=alt.X(f"{x}:{kind}", axis=alt.Axis(labelAngle=0, title=None)), y=alt.Y(f"{y}:Q", title=None),
        tooltip=[f"{x}:{kind}", alt.Tooltip(f"{y}:Q", format=",.0f")])
    if signed:   # red = loss, green = profit
        color = alt.condition(f"datum['{y}'] < 0", alt.value("#ef5350"), alt.value("#66bb6a"))
        mark = base.mark_bar(cornerRadius=4).encode(color=color)
    else:
        mark = base.mark_line(color="#a78bfa") if line else base.mark_bar(color="#a78bfa", cornerRadius=3)
    st.altair_chart(mark.properties(height=340), width="stretch")

def stats(period):
    d = f[f.period == period]
    n = len(d)
    if n == 0:
        return None
    # Night store cost cannot be split between experiment groups, so it applies only to "All"
    fixed = nights.cost.sum() if period == "Night" and grp == "All" else 0
    return {"orders": n, "gmv": (d.gmv - d.refunded).sum(), "aov": d.gmv.mean(),
            "ontime": 100 * d.on_time.mean(), "refund": 100 * d.refunded.sum() / d.gmv.sum(),
            "cm": (d.cm.sum() - fixed) / n}

day, nt = stats("Day"), stats("Night")
night = f[f.period == "Night"]

if nt:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Night orders", f"{nt['orders']:,}", border=True)
    c2.metric("Night margin / order" + ("" if grp == "All" else " (before store cost)"), f"₹{nt['cm']:.1f}", border=True)
    c3.metric("Day margin / order", f"₹{day['cm']:.1f}" if day else "-", border=True)
    c4.metric("Night share of orders", f"{100 * nt['orders'] / len(f):.1f}%", border=True)
    if grp == "All":
        if nt["cm"] < 0:
            st.error(f"**Nights are losing money** in this selection: ₹{-nt['cm']:.1f} per order after store cost.")
        else:
            st.success(f"**Nights are profitable** in this selection: ₹{nt['cm']:.1f} per order after store cost.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Day vs night", "🏙️ Cities and trends", "🚚 Free delivery test", "🏪 Stores", "🧮 What-if"])


with tab1:
    rows = [("Orders", "orders", "{:,}"), ("Net GMV (₹)", "gmv", "{:,.0f}"), ("Avg order value (₹)", "aov", "{:.0f}"),
            ("On-time %", "ontime", "{:.1f}"), ("Refund rate %", "refund", "{:.2f}"), ("Contribution margin / order (₹)", "cm", "{:.1f}")]
    st.table(pd.DataFrame({p: [fmt.format(v[k]) for _, k, fmt in rows] for p, v in (("Day", day), ("Night", nt)) if v},
                          index=[r[0] for r in rows]))
    st.subheader("Margin per order by hour, before store cost (₹)")
    chart(f.groupby("hour").cm.mean(), "Hour", "Margin")

with tab2:
    st.subheader("Night profit by city after store cost (₹)")
    if grp == "All":
        g = night.groupby("city").cm.sum().sub(nights.groupby("city").cost.sum(), fill_value=0)
        chart(g, "City", "Profit", signed=True)
    else:
        st.info("Select 'All' groups to see profit after store cost.")
    st.subheader("Night orders per day")
    chart(night.groupby("day").size(), "Date", "Orders", line=True)

with tab3:
    st.subheader("Night orders, since launch")
    users = pd.Series({"control": 20902, "free_delivery": 21098})   # users assigned to each group
    e = o[o.city.isin(cities) & o.day.between(start, end) & (o.period == "Night")]
    e = e.assign(cm=e.net_revenue - e.rider_cost - 7).groupby("grp").agg(orders=("cm", "size"), margin=("cm", "sum"))
    st.table(pd.DataFrame({"Night orders per user": e.orders / users,
                           "Night margin per user (₹, before store cost)": e.margin / users}).round(3))
    if len(cities) < 4:
        st.caption("Per-user figures divide by all assigned users, so compare the two groups, not the totals.")

with tab4:
    st.subheader("Night performance of each store")
    if grp == "All" and len(nights):
        t = nights.groupby(["city", "store_id"]).agg(nights=("night", "size"), cost=("cost", "sum"))
        sold = night.groupby(["city", "store_id"]).agg(orders=("cm", "size"), margin=("cm", "sum"))
        t = t.join(sold).fillna(0)
        t["orders per night"] = (t.orders / t.nights).round(1)
        t["profit (₹)"] = (t.margin - t.cost).round(0)
        t = t[["orders per night", "profit (₹)"]].sort_values("profit (₹)").reset_index()
        st.dataframe(t, hide_index=True, width="stretch")
        st.download_button("Download as CSV", t.to_csv(index=False), "night_stores.csv", "text/csv")
    else:
        st.info("Select 'All' groups to see store profit.")

with tab5:
    st.subheader("What would it take for a night store to break even?")
    per_night = st.slider("Orders per store per night", 10, 80, 33)
    margin = st.slider("Margin per order before store cost (₹)", 20, 100, 49)
    cost = st.slider("Store cost per night (₹)", 1000, 4000, 2300, step=100)
    profit = per_night * margin - cost
    a, b = st.columns(2)
    a.metric("Profit per store per night", f"₹{profit:,.0f}", border=True)
    b.metric("Orders needed to break even", f"{-(-cost // margin)}", border=True)
    st.caption("A simple calculator: it does not predict how a fee change would affect the number of orders.")
