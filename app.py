import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Geopolitical Supply Chain Risk Simulator", page_icon="🌍", layout="wide")
st.title("🌍 Geopolitical Supply Chain Risk Simulator")
st.caption("Synthetic, scenario-based simulation: geopolitical shocks → sourcing, transport, inventory, cost, and service outcomes.")

st.sidebar.header("Simulation controls")
scenario = st.sidebar.selectbox(
    "Scenario",
    ["Baseline (no major shock)", "Russia–Ukraine escalation", "US–Iran escalation / Strait of Hormuz risk",
     "Combined geopolitical shocks", "Custom shock"],
)
months = st.sidebar.slider("Simulation horizon (months)", 3, 24, 12)
seed = st.sidebar.number_input("Random seed", min_value=0, max_value=100000, value=42, step=1)
demand_mean = st.sidebar.number_input("Monthly demand (units)", min_value=100, value=10000, step=500)
demand_cv = st.sidebar.slider("Demand variability (coefficient of variation)", 0.0, 0.60, 0.15, 0.05)
initial_inventory = st.sidebar.number_input("Opening inventory (units)", min_value=0, value=8000, step=500)
reorder_point = st.sidebar.number_input("Reorder point (units)", min_value=0, value=7000, step=500)
order_quantity = st.sidebar.number_input("Order quantity (units)", min_value=100, value=12000, step=500)
unit_cost = st.sidebar.number_input("Unit purchase cost ($)", min_value=1.0, value=50.0, step=5.0)
holding_rate = st.sidebar.slider("Annual inventory holding rate (%)", 0.0, 60.0, 24.0, 1.0)
base_lead = st.sidebar.slider("Base lead time (days)", 5, 90, 30, 1)
base_transport = st.sidebar.number_input("Baseline freight cost per unit ($)", min_value=0.0, value=3.5, step=0.25)
base_shortage_penalty = st.sidebar.number_input("Shortage penalty per unit ($)", min_value=0.0, value=20.0, step=5.0)

st.sidebar.subheader("Custom shock settings")
custom_lead_increase = st.sidebar.slider("Custom lead-time increase (%)", 0, 300, 60, 10)
custom_freight_increase = st.sidebar.slider("Custom freight increase (%)", 0, 300, 50, 10)
custom_supply_loss = st.sidebar.slider("Custom supply capacity loss (%)", 0, 80, 20, 5)
custom_energy_increase = st.sidebar.slider("Custom energy/fuel increase (%)", 0, 200, 30, 5)

scenario_params = {
    "Baseline (no major shock)": dict(lead_mult=1.0, freight_mult=1.0, supply_loss=0.0, energy=0.0, duration=0),
    "Russia–Ukraine escalation": dict(lead_mult=1.30, freight_mult=1.25, supply_loss=0.18, energy=0.30, duration=6),
    "US–Iran escalation / Strait of Hormuz risk": dict(lead_mult=1.55, freight_mult=1.65, supply_loss=0.12, energy=0.55, duration=5),
    "Combined geopolitical shocks": dict(lead_mult=1.85, freight_mult=2.05, supply_loss=0.30, energy=0.75, duration=7),
    "Custom shock": dict(lead_mult=1 + custom_lead_increase/100, freight_mult=1 + custom_freight_increase/100,
                         supply_loss=custom_supply_loss/100, energy=custom_energy_increase/100, duration=6),
}
p = scenario_params[scenario]

st.markdown("""
**Use case:** a procurement/logistics team stress-tests a fictional company that imports a critical component.
The shocks are stylized assumptions—not forecasts, real-time risk estimates, or claims that any particular conflict
will produce the modeled outcome. The Russia–Ukraine scenario represents energy, commodity, sanctions/compliance,
and regional transport uncertainty. The US–Iran scenario represents oil-price volatility, maritime risk, insurance,
rerouting, and potential Strait of Hormuz disruption. The combined scenario applies correlated stress.
""")

rng = np.random.default_rng(int(seed))
rows = []
inventory = float(initial_inventory)
pipeline = []
lost_sales_total = 0.0
for m in range(1, months + 1):
    shock_active = m <= p["duration"]
    lead_mult = p["lead_mult"] if shock_active else 1.0
    freight_mult = p["freight_mult"] if shock_active else 1.0
    supply_loss = p["supply_loss"] if shock_active else 0.0
    energy_mult = 1 + (p["energy"] if shock_active else 0.0)

    # Synthetic demand; clip to avoid unrealistic negative values.
    demand = max(0, int(rng.normal(demand_mean, demand_mean * demand_cv)))
    # Delivery arrivals based on pipeline entries (arrival month, units); order delays are randomized.
    arrived = sum(q for arrival_m, q in pipeline if arrival_m <= m)
    pipeline = [(arrival_m, q) for arrival_m, q in pipeline if arrival_m > m]
    inventory += arrived

    # Capacity reduction and lead-time uncertainty affect replenishment.
    effective_order_qty = int(order_quantity * (1 - supply_loss))
    effective_lead_days = max(1, int(round(base_lead * lead_mult * rng.lognormal(mean=0, sigma=0.08))))
    lead_months = max(1, int(np.ceil(effective_lead_days / 30)))
    if inventory <= reorder_point:
        # Order once per month when below reorder point; supply reduction is applied to order quantity.
        pipeline.append((m + lead_months, effective_order_qty))

    fulfilled = min(inventory, demand)
    shortage = demand - fulfilled
    inventory -= fulfilled
    lost_sales_total += shortage

    average_inventory_proxy = max(0, inventory + sum(q for _, q in pipeline) * 0.35)
    holding_cost = average_inventory_proxy * unit_cost * (holding_rate / 100) / 12
    freight_cost = (arrived + effective_order_qty * (1 if shock_active else 0)) * base_transport * freight_mult
    energy_cost = (arrived + effective_order_qty * (1 if shock_active else 0)) * base_transport * max(0, energy_mult - 1) * 0.35
    shortage_cost = shortage * base_shortage_penalty
    purchase_cost = effective_order_qty * unit_cost if inventory <= reorder_point else 0.0

    rows.append({
        "Month": f"M{m}",
        "Demand (units)": demand,
        "Arrivals (units)": arrived,
        "Orders placed (units)": effective_order_qty if inventory <= reorder_point else 0,
        "Inventory end (units)": inventory,
        "Shortage (units)": shortage,
        "Service level (%)": 100 * fulfilled / demand if demand else 100,
        "Lead time (days)": effective_lead_days,
        "Freight multiplier": freight_mult,
        "Holding cost ($)": holding_cost,
        "Freight cost ($)": freight_cost,
        "Energy surcharge ($)": energy_cost,
        "Shortage cost ($)": shortage_cost,
        "Purchase cost ($)": purchase_cost,
        "Total modeled cost ($)": holding_cost + freight_cost + energy_cost + shortage_cost + purchase_cost,
    })

df = pd.DataFrame(rows)
total_demand = df["Demand (units)"].sum()
total_shortage = df["Shortage (units)"].sum()
weighted_service = 100 * (total_demand - total_shortage) / total_demand if total_demand else 100
total_cost = df["Total modeled cost ($)"].sum()
base_df = None

# Baseline comparator with same seed and controls; calculate as independent baseline by resetting RNG.
def run_sim(params, seed_value):
    local_rng = np.random.default_rng(int(seed_value))
    inv = float(initial_inventory)
    pipe = []
    out = []
    for mm in range(1, months + 1):
        active = mm <= params["duration"]
        lm = params["lead_mult"] if active else 1.0
        fm = params["freight_mult"] if active else 1.0
        sl = params["supply_loss"] if active else 0.0
        em = 1 + (params["energy"] if active else 0.0)
        dem = max(0, int(local_rng.normal(demand_mean, demand_mean * demand_cv)))
        arrivals = sum(q for am, q in pipe if am <= mm)
        pipe = [(am, q) for am, q in pipe if am > mm]
        inv += arrivals
        eff_qty = int(order_quantity * (1-sl))
        eff_lead = max(1, int(round(base_lead * lm * local_rng.lognormal(mean=0, sigma=0.08))))
        lmths = max(1, int(np.ceil(eff_lead/30)))
        should_order = inv <= reorder_point
        if should_order:
            pipe.append((mm+lmths, eff_qty))
        fulfilled_units = min(inv, dem)
        sh = dem-fulfilled_units
        inv -= fulfilled_units
        avg_inv = max(0, inv + sum(q for _,q in pipe)*0.35)
        hc = avg_inv * unit_cost * (holding_rate/100)/12
        freight = (arrivals + eff_qty*(1 if active else 0)) * base_transport * fm
        energy = (arrivals + eff_qty*(1 if active else 0))*base_transport*max(0,em-1)*0.35
        sc = sh*base_shortage_penalty
        pc = eff_qty*unit_cost if should_order else 0
        out.append({"Month": f"M{mm}", "Demand (units)": dem, "Arrivals (units)": arrivals,
                    "Orders placed (units)": eff_qty if should_order else 0, "Inventory end (units)": inv,
                    "Shortage (units)": sh, "Service level (%)": 100*fulfilled_units/dem if dem else 100,
                    "Lead time (days)": eff_lead, "Freight multiplier": fm, "Holding cost ($)": hc,
                    "Freight cost ($)": freight, "Energy surcharge ($)": energy, "Shortage cost ($)": sc,
                    "Purchase cost ($)": pc, "Total modeled cost ($)": hc+freight+energy+sc+pc})
    return pd.DataFrame(out)

baseline = run_sim(scenario_params["Baseline (no major shock)"], seed)
shock = run_sim(p, seed)

def metrics(frame):
    d = frame["Demand (units)"].sum()
    s = frame["Shortage (units)"].sum()
    return {
        "Total demand": d,
        "Total shortage": s,
        "Service level": 100*(d-s)/d if d else 100,
        "Total cost": frame["Total modeled cost ($)"].sum(),
        "Mean lead time": frame["Lead time (days)"].mean(),
        "Mean freight multiplier": frame["Freight multiplier"].mean(),
    }

bm, sm = metrics(baseline), metrics(shock)
c1,c2,c3,c4 = st.columns(4)
c1.metric("Scenario service level", f"{sm['Service level']:.1f}%", f"{sm['Service level']-bm['Service level']:+.1f} pp vs baseline")
c2.metric("Shortage volume", f"{sm['Total shortage']:,.0f} units", f"{sm['Total shortage']-bm['Total shortage']:+,.0f} vs baseline")
c3.metric("Total modeled cost", f"${sm['Total cost']:,.0f}", f"{sm['Total cost']-bm['Total cost']:+,.0f} vs baseline")
c4.metric("Mean lead time", f"{sm['Mean lead time']:.1f} days", f"{sm['Mean lead time']-bm['Mean lead time']:+.1f} days vs baseline")

st.subheader("Monthly operating outcomes")
fig = px.line(shock, x="Month", y=["Inventory end (units)", "Shortage (units)"], markers=True,
              title="Ending inventory and unmet demand")
st.plotly_chart(fig, use_container_width=True)
fig2 = px.bar(shock, x="Month", y=["Holding cost ($)", "Freight cost ($)", "Energy surcharge ($)", "Shortage cost ($)"],
              title="Monthly cost components")
st.plotly_chart(fig2, use_container_width=True)
fig3 = px.line(pd.DataFrame({"Month": shock["Month"], "Scenario": shock["Service level (%)"],
                             "Baseline": baseline["Service level (%)"]}), x="Month", y=["Scenario","Baseline"],
                markers=True, title="Monthly service level: scenario vs baseline")
st.plotly_chart(fig3, use_container_width=True)

st.subheader("Scenario comparison")
comparison = pd.DataFrame([
    {"Metric": "Total modeled cost ($)", "Baseline": bm["Total cost"], "Selected scenario": sm["Total cost"]},
    {"Metric": "Total shortage (units)", "Baseline": bm["Total shortage"], "Selected scenario": sm["Total shortage"]},
    {"Metric": "Service level (%)", "Baseline": bm["Service level"], "Selected scenario": sm["Service level"]},
    {"Metric": "Average lead time (days)", "Baseline": bm["Mean lead time"], "Selected scenario": sm["Mean lead time"]},
    {"Metric": "Average freight multiplier", "Baseline": bm["Mean freight multiplier"], "Selected scenario": sm["Mean freight multiplier"]},
])
st.dataframe(comparison, use_container_width=True, hide_index=True)
st.subheader("Monthly simulation table")
st.dataframe(shock.round(2), use_container_width=True, hide_index=True)
st.download_button("Download scenario data (CSV)", shock.to_csv(index=False).encode("utf-8"),
                  file_name="scenario_simulation.csv", mime="text/csv")
st.download_button("Download baseline data (CSV)", baseline.to_csv(index=False).encode("utf-8"),
                  file_name="baseline_simulation.csv", mime="text/csv")

st.subheader("Interpretation and management actions")
st.markdown("""
- **Inventory policy:** compare reorder point, order quantity, and holding-rate trade-offs. Higher buffers may protect service but raise carrying cost.
- **Transport:** freight multipliers represent stylized rerouting, fuel, insurance, and congestion pressure; actual costs depend on route, cargo, contracts, and carrier.
- **Shortages:** unmet demand is modeled as lost sales (not backorders). Shortage penalties represent an illustrative economic consequence.
- **Sourcing:** the single-source structure is intentionally simple. A next version could model suppliers by country, substitution, allocation, and dual sourcing.
- **Risk interpretation:** scenarios are assumptions for learning and decision support, not forecasts. No scenario probability is assigned.
""")
st.caption("Synthetic data only. Currency is USD. Results are sensitive to parameter choices and simplifications.")
