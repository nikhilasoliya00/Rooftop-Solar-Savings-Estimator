"""Rooftop solar model: daily weather to energy yield, and yield to savings and payback.

A simplified model in the style of the PVWatts calculator. It is good enough to compare cities and
test assumptions, and it is no substitute for a design tool or a site visit.

Energy:  kWh per kWp per day = sunshine (kWh/m2) x plane-of-array gain x system efficiency x temperature factor
"""
import numpy as np
import pandas as pd

# Model constants (the SQL view in build_database.py uses the same values)
POA_GAIN = 1.05            # panels tilted towards the sun collect a little more than a flat surface
SYSTEM_EFFICIENCY = 0.86   # inverter, wiring, dust and mismatch losses together (14%)
TEMP_COEFFICIENT = -0.004  # panel output falls 0.4% for every degree the cell is above 25 C
CELL_TEMP_RISE = 20        # cells run about 20 C hotter than the air in strong sun


def daily_yield(radiation_mj_m2, temp_max_c, temp_mean_c):
    """Energy in kWh produced per kWp of panels on each day."""
    sunshine_kwh = np.asarray(radiation_mj_m2) / 3.6            # 1 kWh = 3.6 MJ
    daytime_air_temp = (np.asarray(temp_max_c) + np.asarray(temp_mean_c)) / 2
    cell_temp = daytime_air_temp + CELL_TEMP_RISE
    temp_factor = np.minimum(1.0, 1 + TEMP_COEFFICIENT * (cell_temp - 25))
    return sunshine_kwh * POA_GAIN * SYSTEM_EFFICIENCY * temp_factor


def irr(cash_flows, lo=-0.99, hi=1.0):
    """Internal rate of return by bisection. Returns nan when there is no sign change."""
    f = lambda r: sum(cf / (1 + r) ** t for t, cf in enumerate(cash_flows))
    if f(lo) * f(hi) > 0:
        return float("nan")
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def project(yield_kwh_per_kwp, capacity_kw=3.0, cost_per_kw=60000, tariff=8.0, tariff_growth=0.03,
            degradation=0.005, om_share=0.01, inverter_cost_share=0.08, inverter_year=12,
            discount=0.08, years=25):
    """Yearly cash flows of a rooftop system.

    All the energy is valued at the tariff, as under net metering (what is exported earns the same
    as what is saved). Money is in rupees. Year 0 is the purchase.
    """
    capex = capacity_kw * cost_per_kw
    rows = [dict(year=0, energy_kwh=0.0, savings=0.0, costs=capex, net=-capex)]
    for y in range(1, years + 1):
        energy = yield_kwh_per_kwp * capacity_kw * (1 - degradation) ** (y - 1)
        savings = energy * tariff * (1 + tariff_growth) ** (y - 1)
        costs = capex * om_share
        if y == inverter_year:
            costs += capex * inverter_cost_share
        rows.append(dict(year=y, energy_kwh=energy, savings=savings, costs=costs, net=savings - costs))
    cf = pd.DataFrame(rows)
    cf["cumulative"] = cf["net"].cumsum()
    return cf


def summary(cf, discount=0.08):
    """Payback (years, interpolated), NPV and IRR of a cash-flow table from project()."""
    cum = cf["cumulative"].to_numpy()
    paid = np.where(cum >= 0)[0]
    if len(paid) == 0:
        payback = float("nan")
    else:
        k = paid[0]
        payback = k - 1 + (-cum[k - 1]) / cf["net"].iloc[k] if k > 0 else 0.0
    npv = sum(cf["net"].iloc[t] / (1 + discount) ** t for t in range(len(cf)))
    return {"payback_years": payback, "npv": npv, "irr": irr(cf["net"].tolist()),
            "year1_savings": cf["savings"].iloc[1], "lifetime_net": cf["cumulative"].iloc[-1]}
