"""Sum explicit apparent-power entries and supplied factors, without code inference."""

from decimal import Decimal, localcontext

from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.load_schedule import LoadScheduleInput


def calculate(request: LoadScheduleInput) -> dict:
    with localcontext(calculation_context()) as context:
        context.prec = 100
        connected = Decimal(0)
        demand = Decimal(0)
        entries = []
        for entry in request.entries:
            va = Decimal(entry.connected_va)
            weighted = va * Decimal(entry.demand_factor)
            connected += va
            demand += weighted
            entries.append({"label": entry.label, "connected_va": format(va, "f"),
                            "demand_va": format(weighted, "f")})
        return {"entries": entries, "sum_connected_va": format(connected, "f"),
                "sum_supplied_demand_va": format(demand, "f")}
