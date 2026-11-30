# Geopolitical Supply Chain Risk Simulator

A Streamlit application that simulates how stylized geopolitical shocks can affect a fictional importer of critical components. It includes a baseline, Russia–Ukraine escalation, US–Iran / Strait of Hormuz risk, combined shocks, and user-defined shocks.

## Learning / decision use case

A procurement and logistics manager is stress-testing a fictional firm that imports a critical component. The model illustrates how geopolitical and political-economic channels may transmit into:

- commodity / energy and fuel prices
- supplier capacity and availability
- transport lead time and freight cost
- inventory buffers and carrying cost
- demand fulfillment, shortage, and shortage penalties
- total modeled cost

All data are synthetic. The scenarios are not forecasts and do not assign probabilities to geopolitical events.

## Included files

- `app.py` — interactive Streamlit simulation, dashboard, scenario comparison, CSV downloads
- `requirements.txt` — Python package dependencies
- `README.md` — installation and usage
- `Geopolitical_Supply_Chain_Simulation_Use_Case.docx` — detailed case narrative, assumptions, model logic, interpretation, limitations, and exercises

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
```

Activate the environment:

**Windows**
```bash
.venv\Scripts\activate
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install packages and start:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The application should open in your browser, usually at `http://localhost:8501`.

## How to use

1. Choose a geopolitical scenario in the sidebar.
2. Set simulation horizon, random seed, demand, opening stock, replenishment policy, costs, and baseline lead time.
3. For `Custom shock`, use the custom shock controls.
4. Review KPI cards, monthly inventory and shortage chart, cost breakdown, service-level chart, and scenario comparison.
5. Download the selected scenario and baseline CSV outputs.

## Scenario assumptions

| Scenario | Lead-time multiplier | Freight multiplier | Supply capacity reduction | Energy/fuel shock | Duration |
|---|---:|---:|---:|---:|---:|
| Baseline | 1.00 | 1.00 | 0% | 0% | 0 months |
| Russia–Ukraine escalation | 1.30 | 1.25 | 18% | 30% | 6 months |
| US–Iran / Hormuz risk | 1.55 | 1.65 | 12% | 55% | 5 months |
| Combined shocks | 1.85 | 2.05 | 30% | 75% | 7 months |
| Custom | User-defined | User-defined | User-defined | User-defined | 6 months |

These are pedagogical settings. Change them freely; they are not calibrated to observed data.

## Model logic (simplified)

- Demand is generated using a normal distribution and clipped at zero.
- Inventory receives scheduled arrivals from a replenishment pipeline.
- A periodic reorder rule places a fixed order when inventory is at or below the reorder point.
- During a shock, order quantities are reduced by a synthetic capacity-loss factor.
- Lead times are stochastic, using a lognormal multiplier around scenario-adjusted lead time.
- Shortages are modeled as lost sales: demand not covered by inventory is not backordered.
- Holding, freight, energy surcharge, shortage penalty, and purchase costs are tracked as modeled components.
- The baseline and selected scenario use the same random seed for a more interpretable comparison, although the simulation is not a full paired stochastic experiment.

## Limitations and suggested extensions

This is an educational prototype, not a calibrated digital twin or a forecast. It omits supplier-level networks, actual port and route data, detailed customs / sanctions compliance, substitution, multi-echelon inventory, capacity allocation, working-capital financing, price elasticity, backorders, and correlated multi-source disruptions. Costs are illustrative and not accounting-grade. The current ordering and cost logic is intentionally transparent; validate and revise it before using it for operational decisions.

Potential extensions: multi-supplier country risk, alternate route choices, shipment modes, risk probabilities, Monte Carlo replications, safety-stock optimization, backorders, product priority, carbon emissions, FX, tariffs, and a dashboard for sensitivity analysis.

## Disclaimer

Geopolitical scenarios are fictionalized and simplified. This application is not a political forecast, investment advice, or a substitute for procurement, logistics, legal, or compliance expertise.
