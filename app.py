import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Material Control Center",
    page_icon="🏗️",
    layout="wide"
)

st.title("Material Control Center")
st.caption("Semiconductor Construction | Supply Chain Operations")
st.info("Independent portfolio project using fictional sample data.")

data = [
    ["Cable Trays",120,90,100,200,"Warehouse A","Pending","2026-12-10","2026-12-15"],
    ["Steel Pipes",200,200,100,250,"Warehouse B","Ready to Issue","2026-12-12","2026-12-10"],
    ["Control Panels",50,30,40,100,"Warehouse A","Pending","2026-12-15","2026-12-18"],
    ["HVAC Units",25,25,15,40,"Zone C","Ready to Issue","2026-12-16","2026-12-14"],
    ["Safety Valves",80,45,50,120,"Warehouse B","Pending","2026-12-18","2026-12-16"],
    ["Cable Supports",150,100,110,200,"Warehouse A","Pending","2026-12-20","2026-12-18"],
    ["Air Filters",60,60,30,100,"Zone C","Ready to Issue","2026-12-22","2026-12-20"],
    ["Water Pumps",20,10,15,40,"Warehouse B","Pending","2026-12-24",None]
]

columns = [
    "Material","Required","Available",
    "Min Stock","Max Stock","Location",
    "Issue Status","Required Date","ETA"
]

df = pd.DataFrame(data, columns=columns)

with st.expander("Update Material Information"):
    df = st.data_editor(
        df,
        hide_index=True,
        disabled=["Material"],
        column_config={
            c: st.column_config.NumberColumn(
                c, min_value=0, required=True
            )
            for c in ["Required","Available",
                      "Min Stock","Max Stock"]
        }
    )

if df[["Required","Available","Min Stock","Max Stock"]].isna().any().any():
    st.error("Please enter all stock quantities.")
    st.stop()

if (df["Max Stock"] < df["Min Stock"]).any():
    st.error("Max Stock must be greater than or equal to Min Stock.")
    st.stop()

df["Shortage"] = (
    df["Required"] - df["Available"]
).clip(lower=0)

df["Inventory Alert"] = df.apply(
    lambda r: "Reorder"
    if r["Available"] < r["Min Stock"]
    else "Excess Stock"
    if r["Available"] > r["Max Stock"]
    else "Normal", axis=1
)

df["Replenishment Qty"] = df.apply(
    lambda r: r["Max Stock"] - r["Available"]
    if r["Inventory Alert"] == "Reorder"
    else 0, axis=1
)

df["Required Date"] = pd.to_datetime(
    df["Required Date"], errors="coerce"
)
df["ETA"] = pd.to_datetime(
    df["ETA"], errors="coerce"
)

def material_status(r):
    if r["Shortage"] == 0:
        return "Ready"
    if pd.isna(r["ETA"]):
        return "Missing ETA"
    if pd.isna(r["Required Date"]):
        return "Missing Required Date"
    if r["ETA"] > r["Required Date"]:
        return "At Risk"
    return "On Track"

df["Status"] = df.apply(
    material_status, axis=1
)

df["Potential Delay Days"] = df.apply(
    lambda r: 0 if r["Shortage"] == 0
    else None if pd.isna(r["ETA"])
    or pd.isna(r["Required Date"])
    else max(
        0,(r["ETA"]-r["Required Date"]).days
    ), axis=1
).astype("Int64")

ready = (df["Status"] == "Ready").sum()
risk = (df["Status"] == "At Risk").sum()
reorder = (
    df["Inventory Alert"] == "Reorder"
).sum()

a,b,c,d = st.columns(4)

a.metric("Work Packages",len(df))
b.metric("Material Readiness",f"{ready/len(df):.1%}")
c.metric("Delivery Risks",int(risk))
d.metric("Reorder Alerts",int(reorder))

t1,t2,t3,t4 = st.tabs([
    "Overview",
    "Inventory Control",
    "Warehouse Management",
    "Schedule Risk"
])

with t1:
    st.subheader("Material Availability")
    st.bar_chart(
        df.set_index("Material")[
            ["Required","Available"]
        ]
    )
    st.dataframe(
        df[["Material","Required","Available",
            "Shortage","Status"]],
        hide_index=True
    )

with t2:
    st.subheader("Min-Max Inventory Control")
    st.dataframe(
        df[["Material","Available","Min Stock",
            "Max Stock","Inventory Alert",
            "Replenishment Qty"]],
        hide_index=True
    )
    st.caption(
        "Replenishment estimates exclude open purchase orders."
    )

with t3:
    st.subheader("Warehouse Coordination")
    location = st.selectbox(
        "Storage Location",
        ["All"] + sorted(df["Location"].dropna().unique().tolist())
    )
    warehouse = df if location == "All" else df[
        df["Location"] == location
    ]
    st.dataframe(
        warehouse[["Material","Location",
                   "Available","Issue Status"]],
        hide_index=True
    )

with t4:
    st.subheader("Construction Schedule Risk")
    risks = df[df["Status"].isin([
        "At Risk","Missing ETA",
        "Missing Required Date"
    ])].copy()

    risks["Recommended Action"] = risks[
        "Status"
    ].map({
        "At Risk":"Expedite Delivery",
        "Missing ETA":"Confirm Supplier ETA",
        "Missing Required Date":"Confirm Need Date"
    })

    st.dataframe(
        risks[["Material","Shortage","Status",
               "Potential Delay Days",
               "Recommended Action"]],
        hide_index=True
    )
    st.caption(
        "Potential material delays are not confirmed construction delays."
    )

st.download_button(
    "Export Material Report",
    df.to_csv(index=False),
    "material_report.csv",
    "text/csv"
)

st.divider()
st.caption(
    "Portfolio Project | Nikitha Reddy"
)
