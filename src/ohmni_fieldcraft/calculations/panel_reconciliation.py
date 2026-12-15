"""Compare independent printed VA columns without inferring loads or demand factors."""

from collections import defaultdict
from decimal import Decimal, Inexact, Rounded, localcontext

from ohmni_fieldcraft.contracts.electrical import calculation_context
from ohmni_fieldcraft.contracts.panel_reconciliation import (
    Column,
    ColumnComparison,
    Panel,
    PanelReconciliationInput,
    PanelReconciliationValues,
    PanelResult,
    RepeatedGap,
)


def _compare(panel: Panel, column: Column) -> ColumnComparison:
    field = f"{column}_va"
    printed = getattr(panel.printed_total, field)
    total = sum((Decimal(getattr(row, field)) for row in panel.categories), Decimal(0))
    gap = Decimal(printed) - total
    return ColumnComparison(
        category_sum_va=format(total, "f"),
        printed_total_va=printed,
        gap_va=format(gap.normalize(), "f"),
        matches=gap == 0,
    )


def calculate(request: PanelReconciliationInput) -> PanelReconciliationValues:
    panels = []
    conflicts = []
    occurrences: dict[tuple[Column, str], list[str]] = defaultdict(list)
    # At most 200 rows of 12 whole and 12 fractional digits per column.
    with localcontext(calculation_context()) as context:
        context.traps[Inexact] = context.traps[Rounded] = True
        for panel in request.panels:
            result = PanelResult(
                panel_id=panel.panel_id,
                connected=_compare(panel, "connected"),
                demand=_compare(panel, "demand"),
            )
            panels.append(result)
            for column, reading in (("connected", result.connected), ("demand", result.demand)):
                if reading.matches:
                    continue
                occurrences[column, reading.gap_va].append(panel.panel_id)
                conflicts.append(
                    f"{panel.panel_id} {column} printed total {reading.printed_total_va} VA "
                    f"minus category sum {reading.category_sum_va} VA = {reading.gap_va} VA"
                )
    repeated = [
        RepeatedGap(column=column, gap_va=gap, panel_ids=ids)
        for (column, gap), ids in occurrences.items()
        if len(ids) > 1
    ]
    return PanelReconciliationValues(
        panels=panels, repeated_gaps=repeated, source_conflicts=conflicts,
    )
