import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

st.set_page_config(page_title="Workora | Business Intelligence", page_icon="📊", layout="wide")

DATA = Path(__file__).parent

@st.cache_data
def load_data():
    traffic = pd.read_csv(DATA / "web_traffic.csv")
    checkout = pd.read_csv(DATA / "checkout_ab_test.csv")
    churn_raw = pd.read_csv(DATA / "customer_churn.csv")
    regional = pd.read_csv(DATA / "regional_market.csv")

    traffic["Date"] = pd.to_datetime(traffic["Date"], errors="coerce")
    checkout["Timestamp"] = pd.to_datetime(checkout["Timestamp"], errors="coerce")

    # Customer retention cleaning, documented in the README.
    churn = churn_raw.drop_duplicates(subset="CustomerID", keep="first").copy()
    churn["Region"] = churn["Region"].fillna("Unknown")
    churn["TotalChargesINR"] = pd.to_numeric(churn["TotalChargesINR"], errors="coerce")
    churn["TotalChargesINR"] = churn["TotalChargesINR"].fillna(churn["TotalChargesINR"].median())

    return traffic, checkout, churn, regional, churn_raw

traffic, checkout, churn, regional, churn_raw = load_data()

st.title("📊 Workora Business Intelligence Dashboard")
st.caption("Interactive learning dashboard | Synthetic sample data — not actual Workora business results")

# Sidebar filters
st.sidebar.header("Dashboard filters")
date_min = min(traffic["Date"].min().date(), checkout["Timestamp"].min().date())
date_max = max(traffic["Date"].max().date(), checkout["Timestamp"].max().date())
date_range = st.sidebar.date_input("Date range", value=(date_min, date_max), min_value=date_min, max_value=date_max)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = date_min, date_max

region_values = sorted(set(traffic["Region"].dropna().astype(str)) |
                       set(churn["Region"].dropna().astype(str)) |
                       set(regional["State"].dropna().astype(str)))
selected_region = st.sidebar.selectbox("Region", ["All regions"] + region_values)

category_dimension = st.sidebar.selectbox(
    "Category filter applies to",
    ["All categories", "Traffic source", "Subscription type", "Population segment", "A/B variant"]
)
category_value = "All"
if category_dimension == "Traffic source":
    opts = sorted(traffic["Source"].dropna().unique())
elif category_dimension == "Subscription type":
    opts = sorted(churn["SubscriptionType"].dropna().unique())
elif category_dimension == "Population segment":
    opts = sorted(regional["PopulationSegment"].dropna().unique())
elif category_dimension == "A/B variant":
    opts = sorted(checkout["Variant"].dropna().unique())
else:
    opts = []
if opts:
    category_value = st.sidebar.selectbox("Category value", ["All"] + list(opts))

st.sidebar.divider()
st.sidebar.caption("Region filters use each dataset's own region field. Date filters affect traffic and checkout datasets; customer and regional files do not contain dates.")

# Apply filters without forcing unrelated datasets into a false join.
t = traffic[(traffic["Date"].dt.date >= start_date) & (traffic["Date"].dt.date <= end_date)].copy()
a = checkout[(checkout["Timestamp"].dt.date >= start_date) & (checkout["Timestamp"].dt.date <= end_date)].copy()
c = churn.copy()
r = regional.copy()

if selected_region != "All regions":
    t = t[t["Region"].astype(str) == selected_region]
    c = c[c["Region"].astype(str) == selected_region]
    r = r[r["State"].astype(str) == selected_region]

if category_value != "All":
    if category_dimension == "Traffic source":
        t = t[t["Source"] == category_value]
    elif category_dimension == "Subscription type":
        c = c[c["SubscriptionType"] == category_value]
    elif category_dimension == "Population segment":
        r = r[r["PopulationSegment"] == category_value]
    elif category_dimension == "A/B variant":
        a = a[a["Variant"] == category_value]

# KPI calculations
revenue = a["OrderValueINR"].sum()
orders = (a["Converted"] == "Yes").sum()
avg_ticket = revenue / orders if orders else 0
active_customers = (c["Churn"] == "No").sum()
churn_rate = (c["Churn"] == "Yes").mean() if len(c) else 0
sessions = len(t)
registrations = (t["Registered"] == "Yes").sum()
reg_rate = registrations / sessions if sessions else 0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total revenue", f"₹{revenue:,.0f}", help="Sum of OrderValueINR in the filtered checkout records.")
k2.metric("Active customers", f"{active_customers:,}", help="Cleaned customer records where Churn = No.")
k3.metric("Churn rate", f"{churn_rate:.1%}", help="Churn = Yes divided by filtered, cleaned customer records.")
k4.metric("Average ticket size", f"₹{avg_ticket:,.0f}", help="Filtered checkout revenue divided by converted orders.")
k5.metric("Registration rate", f"{reg_rate:.1%}", help="Registered website sessions divided by filtered website sessions.")

st.caption(f"Filtered records: {len(t):,} traffic sessions · {len(a):,} checkout visitors · {len(c):,} customer records · {len(r):,} regional records")

tab1, tab2, tab3, tab4 = st.tabs(["Acquisition & engagement", "Checkout & A/B test", "Customer retention", "Regional intelligence"])

with tab1:
    st.subheader("Acquisition and engagement")
    if t.empty:
        st.info("No website sessions match the current filters.")
    else:
        left, right = st.columns(2)
        trend = t.groupby(t["Date"].dt.date).agg(Sessions=("SessionID", "count"), Registrations=("Registered", lambda x: (x == "Yes").sum())).reset_index()
        trend = trend.rename(columns={"Date": "Day"})
        with left:
            fig = px.line(trend, x="Day", y=["Sessions", "Registrations"], markers=True, title="Sessions and registrations over time")
            st.plotly_chart(fig, use_container_width=True)
        with right:
            src = t.groupby("Source").agg(Sessions=("SessionID", "count"), RegistrationRate=("Registered", lambda x: (x == "Yes").mean()), BounceRate=("Bounced", lambda x: (x == "Yes").mean())).reset_index()
            fig = px.bar(src.sort_values("Sessions", ascending=False), x="Source", y="Sessions", color="RegistrationRate", color_continuous_scale="Blues", title="Traffic by source (color = registration rate)")
            st.plotly_chart(fig, use_container_width=True)
        c1, c2 = st.columns(2)
        with c1:
            dev = t.groupby("DeviceCategory").size().reset_index(name="Sessions")
            st.plotly_chart(px.pie(dev, names="DeviceCategory", values="Sessions", hole=.48, title="Sessions by device"), use_container_width=True)
        with c2:
            funnel = pd.DataFrame({"Stage": ["Sessions", "Started registration", "Registered"],
                                   "Count": [len(t), (t["StartedRegistration"] == "Yes").sum(), (t["Registered"] == "Yes").sum()]})
            st.plotly_chart(px.funnel(funnel, x="Count", y="Stage", title="Registration funnel"), use_container_width=True)
        st.dataframe(src.sort_values("Sessions", ascending=False), use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Checkout conversion and experiment")
    if a.empty:
        st.info("No checkout visitors match the current filters.")
    else:
        exp = a.groupby("Variant").agg(Visitors=("VisitorID", "count"),
             Conversions=("Converted", lambda x: (x == "Yes").sum()),
             ConversionRate=("Converted", lambda x: (x == "Yes").mean()),
             Revenue=("OrderValueINR", "sum")).reset_index()
        left, right = st.columns(2)
        with left:
            st.plotly_chart(px.bar(exp, x="Variant", y="ConversionRate", text=exp["ConversionRate"].map(lambda x: f"{x:.1%}"), title="A/B conversion rate", labels={"ConversionRate":"Conversion rate"}), use_container_width=True)
        with right:
            by_source = a.groupby("TrafficSource").agg(Visitors=("VisitorID","count"), ConversionRate=("Converted",lambda x:(x=="Yes").mean()), Revenue=("OrderValueINR","sum")).reset_index()
            st.plotly_chart(px.bar(by_source, x="TrafficSource", y="Revenue", color="ConversionRate", title="Checkout revenue by traffic source"), use_container_width=True)
        st.markdown("**Experiment summary**")
        st.dataframe(exp, use_container_width=True, hide_index=True)
        st.caption("A/B results are descriptive; no statistical significance test is claimed.")

with tab3:
    st.subheader("Customer retention and churn")
    if c.empty:
        st.info("No customer records match the current filters.")
    else:
        left, right = st.columns(2)
        with left:
            contract = c.groupby("ContractType").agg(Customers=("CustomerID","count"), ChurnRate=("Churn",lambda x:(x=="Yes").mean())).reset_index()
            st.plotly_chart(px.bar(contract, x="ContractType", y="ChurnRate", color="Customers", title="Churn rate by contract type"), use_container_width=True)
        with right:
            sub = c.groupby("SubscriptionType").agg(Customers=("CustomerID","count"), ChurnRate=("Churn",lambda x:(x=="Yes").mean())).reset_index()
            st.plotly_chart(px.bar(sub, x="SubscriptionType", y="ChurnRate", color="Customers", title="Churn rate by subscription"), use_container_width=True)
        left, right = st.columns(2)
        with left:
            st.plotly_chart(px.histogram(c, x="TenureMonths", color="Churn", barmode="overlay", title="Customer tenure distribution"), use_container_width=True)
        with right:
            st.plotly_chart(px.box(c, x="Churn", y="MonthlyChargesINR", points="outliers", title="Monthly charges by churn status"), use_container_width=True)
        st.dataframe(c.groupby("Region").agg(Customers=("CustomerID","count"), ChurnRate=("Churn",lambda x:(x=="Yes").mean())).reset_index(), use_container_width=True, hide_index=True)

with tab4:
    st.subheader("Regional demand and expansion signals")
    if r.empty:
        st.info("No regional records match the current filters.")
    else:
        geo = r.groupby(["State","City"], as_index=False).agg(
            Latitude=("Latitude","mean"), Longitude=("Longitude","mean"),
            SearchDemand=("MonthlySearchDemand","sum"),
            Competitors=("ExistingCompetitors","mean"),
            LeadConversionRate=("LeadConversionRate","mean"),
            AcquisitionCost=("EstimatedAcquisitionCostINR","mean"))
        left, right = st.columns([1.3, 1])
        with left:
            fig = px.scatter_geo(geo, lat="Latitude", lon="Longitude", size="SearchDemand", color="LeadConversionRate",
                hover_name="City", hover_data={"State":True,"SearchDemand":":,", "Competitors":":.1f","AcquisitionCost":":,.0f","Latitude":False,"Longitude":False},
                scope="asia", projection="natural earth", title="Regional demand map (bubble size = search demand)")
            fig.update_geos(lataxis_range=[5, 38], lonaxis_range=[67, 99], showcountries=True, showland=True)
            st.plotly_chart(fig, use_container_width=True)
        with right:
            st.plotly_chart(px.scatter(geo, x="Competitors", y="SearchDemand", size="LeadConversionRate", color="State",
                hover_name="City", title="Demand versus competitor intensity"), use_container_width=True)
        state_summary = r.groupby("State").agg(SearchDemand=("MonthlySearchDemand","sum"),
            AvgCompetitors=("ExistingCompetitors","mean"), AvgLeadConversion=("LeadConversionRate","mean"),
            AvgAcquisitionCost=("EstimatedAcquisitionCostINR","mean")).reset_index().sort_values("SearchDemand", ascending=False)
        st.dataframe(state_summary, use_container_width=True, hide_index=True)

st.divider()
with st.expander("Data preparation, KPI definitions and limitations"):
    st.markdown("""
    - **Revenue:** sum of `OrderValueINR` in the filtered checkout data.
    - **Active customers:** cleaned customer records with `Churn = No`.
    - **Churn %:** records with `Churn = Yes` divided by filtered cleaned customer records.
    - **Average ticket size:** checkout revenue divided by converted visitors.
    - **Registration rate:** registered sessions divided by filtered traffic sessions.
    - **Cleaning:** customer duplicates are removed by `CustomerID` (keep first); missing customer region is labelled `Unknown`; `TotalChargesINR` is parsed numerically and non-numeric `unknown` values are median-imputed.
    - **Outliers:** retained, not deleted or winsorized. This preserves the source values for inspection.
    - **Joins:** no cross-file join is performed because the four files do not share a verified customer/session key. Each tab uses its own source table.
    - **Filter scope:** date affects traffic and checkout only. Region applies to each file's native region/state field. Category applies to the selected category dimension only.
    - **Limitations:** these are synthetic learning records. Customer and regional datasets have no date column; the A/B summary is descriptive and not a significance test.
    """)
