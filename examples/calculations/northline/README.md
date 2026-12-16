<img src="../../../docs/assets/blue-hour-guide.jpg" width="540" alt="Ohmni Fieldcraft — Chicago at blue hour">

# Northline Studio

Mechanical changed the electric heat. Does the service we priced still work?

[Read the practice prints](Practice.pdf) · [Worked answer](Answer.pdf) · [Five worksheets](Worksheets.pdf)

In your unzipped folder, open **examples → calculations → northline → index.html** in a browser to switch between the five saved results. It works offline. GitHub displays the HTML source.

For a fresh check, open Fieldcraft in an agent that can [run the calculators](../../../START-HERE.md#running-a-calculator-for-the-first-time). Ask it this.

> Read Practice.pdf. Show me the loads and assumptions before you calculate. Run commercial-service-study on each input below and compare the results with the saved worksheets. Show me why changing the main alone falls short. Draft the question for the designer.

Heater | Main | Copper | Input | Saved result
---|---|---|---|---
18 kW | 125 A | 1/0 | [Bid](Bid.json) | [Baseline](Bid.md)
30 kW | 125 A | 1/0 | [Addendum](Addendum.json) | [Keep the bid](Addendum.md)
30 kW | 150 A | 2/0 | [Intermediate](Intermediate.json) | [Check the main](Intermediate.md)
30 kW | 175 A | 2/0 | [Wire](Wire.json) | [Check protection](Wire.md)
30 kW | 175 A | 3/0 | [Reprice](Reprice.json) | [Revised allowance](Reprice.md)

The exercise supplies the demand allocations and compares four packages. The three heater banks replace the original three. The separate existing-load method does not apply here. Pricing comes from Q-01. The artwork is illustrative. This fictional national study does not establish local code compliance, utility acceptance or installation approval.
