import random
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

import tracker

st.set_page_config(page_title="TokenWise", page_icon="💰", layout="wide")
st.markdown("""<style>
.stApp {background: linear-gradient(135deg, #F5F3FF, #ECFEFF); color: #1F2937;}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stSidebar"] {background: #EDE9FE;}
h1 {color: #5B21B6;}
h3 {color: #0F766E;}
[data-testid="stMetric"] {background: white; border-radius: 14px;
    box-shadow: 0 4px 14px rgba(91, 33, 182, 0.15);}
[data-testid="stMetricValue"] {color: #6D28D9;}
.stButton button {background: #6D28D9; color: white; border: none;}
</style>""", unsafe_allow_html=True)
st.title("💰 TokenWise")
st.caption("See where your AI money goes, and stop before the budget runs out.")


def add_demo_data():
    models = tracker.table("prices")["model"].tolist()
    features = [("Shop", "chatbot"), ("Shop", "search"), ("Blog", "summarizer")]
    for _ in range(150):
        project, feature = random.choice(features)
        tracker.log_usage(project, feature, random.choice(models),
                          random.randint(500, 5000), random.randint(100, 1000),
                          datetime.now() - timedelta(days=random.randint(0, 20)))


st.sidebar.header("Demo")
st.sidebar.write("Fill the app with sample records.")
if st.sidebar.button("Add demo data", type="primary"):
    add_demo_data()

df = tracker.table("usage")
prices = tracker.table("prices")
dashboard, compare, budgets, settings = st.tabs(
    ["📊 Dashboard", "⚖️ Compare models", "🔔 Budgets", "🏷️ Prices"])

with dashboard:
    if df.empty:
        st.info("No records yet. Click 'Add demo data' in the sidebar.")
    else:
        df["time"] = pd.to_datetime(df["time"], format="ISO8601")
        df["tokens"] = df["input_tokens"] + df["output_tokens"]
        df["source"] = df["project"] + " / " + df["feature"]

        a, b, c = st.columns(3)
        a.metric("💵 Total cost", f"${df['cost'].sum():.4f}", border=True)
        b.metric("🔤 Total tokens", f"{df['tokens'].sum():,}", border=True)
        c.metric("📨 Requests", f"{len(df):,}", border=True)

        by_source = df.groupby("source")["cost"].sum().sort_values(ascending=False)
        st.error(f"🔥 Most expensive: {by_source.index[0]} "
                f"(${by_source.iloc[0]:.4f}, {by_source.iloc[0] / df['cost'].sum():.0%})")

        # Cost jump: last 7 days compared with the 7 days before
        now = pd.Timestamp.now()
        week = df[df["time"] > now - pd.Timedelta(days=7)]
        before = df[(df["time"] <= now - pd.Timedelta(days=7))
                    & (df["time"] > now - pd.Timedelta(days=14))]
        old = before.groupby("source")["cost"].sum()
        for source, cost in week.groupby("source")["cost"].sum().items():
            if source in old and cost > old[source] * 1.5:
                st.warning(f"{source}: cost rose from ${old[source]:.4f} "
                           f"to ${cost:.4f} in the last 7 days")

        left, right = st.columns(2)
        with left.container(border=True):
            st.subheader("Cost by feature")
            st.bar_chart(by_source, horizontal=True, color="#7C3AED")
        with right.container(border=True):
            st.subheader("Cost by model")
            st.bar_chart(df.groupby("model")["cost"].sum(), horizontal=True,
                         color="#0D9488")
        with st.container(border=True):
            st.subheader("Daily tokens")
            st.area_chart(df.groupby(df["time"].dt.date)["tokens"].sum(), color="#7C3AED")
        with st.expander("See all usage records"):
            st.dataframe(df.sort_values("time", ascending=False), hide_index=True)
            st.download_button("Download CSV", df.to_csv(index=False), "usage.csv")

with compare:
    st.write("What would your recorded tokens cost on each model? "
             "This compares price only, not answer quality.")
    result = prices.copy()
    result["total_cost"] = (df["input_tokens"].sum() * result["input_price"]
                            + df["output_tokens"].sum() * result["output_price"]) / 1e6
    st.dataframe(result.sort_values("total_cost"), hide_index=True)

with budgets:
    project = st.text_input("Project name", "Shop")
    amount = st.number_input("Monthly budget (USD)", min_value=0.01, value=1.0)
    if st.button("Save budget"):
        tracker.set_budget(project, amount)
    for name, limit in tracker.table("budgets").itertuples(index=False):
        spent = tracker.month_spend(name)
        st.write(f"**{name}**: ${spent:.4f} of ${limit:.2f}")
        st.progress(float(min(spent / limit, 1.0)))
        if spent >= limit:
            st.error("Limit reached. New requests are blocked by check_limit().")
        elif spent >= limit * 0.8:
            st.warning("More than 80% used.")

with settings:
    st.write("USD per 1 million tokens. The starting values are samples.")
    st.dataframe(prices, hide_index=True)
    model = st.text_input("Model name")
    input_price = st.number_input("Input price", min_value=0.0)
    output_price = st.number_input("Output price", min_value=0.0)
    if st.button("Save price") and model:
        tracker.set_price(model, input_price, output_price)
        st.rerun()