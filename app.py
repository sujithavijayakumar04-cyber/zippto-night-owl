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
st.title("Zippto Night Owl: are late nights making money?")
st.caption("Cleaned, delivered orders from 28 Sep to 22 Nov 2026 (IST). Night = 00:00 to 04:00.")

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

def chart(series, x, y, line=False):
    # Altair charts stay still when you scroll (no zoom or pan)
    d = series.rename(y).rename_axis(x).reset_index()
    base = alt.Chart(d)
    mark = base.mark_line() if line else base.mark_bar()
    kind = "T" if line else "O"
    if line:
        d[x] = pd.to_datetime(d[x])
    st.altair_chart(mark.encode(x=f"{x}:{kind}", y=f"{y}:Q", tooltip=[f"{x}:{kind}", alt.Tooltip(f"{y}:Q", format=",.0f")]),
                    width="stretch")

def summary(period):
    d = f[f.period == period]
    n = len(d)
    if n == 0:
        return None
    # Night store cost cannot be split between experiment groups, so it applies only to "All"
    fixed = nights.cost.sum() if period == "Night" and grp == "All" else 0
    return {"Orders": f"{n:,}", "Net GMV (₹)": f"{(d.gmv - d.refunded).sum():,.0f}",
            "Avg order value (₹)": f"{d.gmv.mean():.0f}", "On-time %": f"{100 * d.on_time.mean():.1f}",
            "Refund rate %": f"{100 * d.refunded.sum() / d.gmv.sum():.2f}",
            "Contribution margin / order (₹)": f"{(d.cm.sum() - fixed) / n:.1f}"}

st.subheader("Day vs night")
st.table(pd.DataFrame({p: summary(p) for p in ("Day", "Night") if summary(p)}))
if grp != "All":
    st.info("With one experiment group selected, night margin excludes the fixed store cost.")

night = f[f.period == "Night"]
st.subheader("Night profit by city after store cost (₹)")
g = night.groupby("city").cm.sum().sub(nights.groupby("city").cost.sum(), fill_value=0)
if grp == "All":
    chart(g, "City", "Profit")
else:
    st.caption("Select 'All' groups to see profit after store cost.")

left, right = st.columns(2)
left.subheader("Night orders per day")
with left:
    chart(night.groupby("day").size(), "Date", "Orders", line=True)
right.subheader("Margin per order by hour, before store cost (₹)")
with right:
    chart(f.groupby("hour").cm.mean(), "Hour", "Margin")

st.subheader("Free delivery experiment (night, since launch)")
users = pd.Series({"control": 20902, "free_delivery": 21098})   # users assigned to each group
e = o[o.city.isin(cities) & o.day.between(start, end) & (o.period == "Night")]
e = e.assign(cm=e.net_revenue - e.rider_cost - 7).groupby("grp").agg(orders=("cm", "size"), margin=("cm", "sum"))
st.table(pd.DataFrame({"Night orders per user": e.orders / users,
                       "Night margin per user (₹, before store cost)": e.margin / users}).round(3))
if len(cities) < 4:
    st.caption("Per-user figures divide by all assigned users, so compare the two groups, not the totals.")
