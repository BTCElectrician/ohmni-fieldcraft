# Workflow: material request and reconciliation

## Purpose

Make a clear request and compare what was requested, delivered, and counted.
It intentionally separates facts from a decision to order, return, or accept.

## Bring

- item description, unit, requested quantity, workfront, and source reference;
- received quantity/delivery ticket when available; and
- substitutions, damage, backorders, and count uncertainty.

Start with [material-request-reconciliation.csv](../templates/material-request-reconciliation.csv).
See the fictional [input notes](../examples/warehouse/input-notes.md) and
completed [reconciliation](../examples/warehouse/material-reconciliation.csv).

## Do it

1. Copy the CSV into the private job folder. One row is one item; list every
   relevant source reference (for example, the request and its delivery ticket).
2. Record requested and received quantities exactly as supplied. Leave a blank
   or write `unknown` rather than inventing a count.
3. Calculate the variance only when both comparable quantities and units are
   stated: **received minus requested**. A negative value is short; a positive
   value is over the stated request. If units differ, ask for conversion or use
   only the compatible conversion described in
   [unit-conversion.md](../calculators/steps/unit-conversion.md).
4. Review the **Human decision** column with the responsible purchaser/foreman:
   accept, query, hold, return, or request more. Record the decision; Fieldcraft
   never places an order.

## Output

An editable CSV showing request, receipt, variance, source, and decision state.

**No-claim:** this log does not prove inventory, authorize purchase, or certify
that a substitute is electrically suitable.
