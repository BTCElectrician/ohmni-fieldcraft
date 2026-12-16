<img src="../../docs/assets/fieldcraft.png" width="224" alt="Ohmni Fieldcraft">

## The route got 180 feet longer. Can we still pull #6?

On our [fictional practice job](../../examples/print-review/README.md#what-the-crew-should-catch), the new plan routes
the air handler feed around the production floor. Keep the same load and
#6 copper and we're **over the job's 3% voltage-drop limit**.

| AHU-2 feed | One-way run | Running voltage drop |
| --- | ---: | ---: |
| [Old plan](../../examples/print-review/Prints/E-201_rev0_2026-11-04.pdf) | 240 ft | 2.58% |
| [Current plan](../../examples/print-review/Prints/E-201_rev1_2026-11-18.pdf) | 420 ft | **4.51%** |

If you want to brush up on [the formula](../../knowledge/calculations/voltage-drop.md),
here's what I'd ask.

> Walk me through the voltage drop on AHU-2. Show me where each number
> came from on the prints. Let me check the inputs, then run both lengths
> and show me how to work it out by hand.

[![Concept illustration of MDP-1 to AHU-2. Dashed gold shows the original run. Solid cyan follows the revised overhead route.](../../docs/assets/ahu-2-route.jpg)](https://raw.githubusercontent.com/BTCElectrician/ohmni-fieldcraft/main/docs/assets/ahu-2-route.jpg)

Tap the illustration to enlarge it.

[Open the marked practice drawing](field-brief.pdf) · [Original graphic](../../docs/assets/ahu-2-print-review.png)

The same review turned up a reason to hold the exhaust fan order. Electrical
shows **480 V**. Mechanical calls for a **208 V** package. You get the sheet
and note on each side and a question you can take straight to coordination.

[Try the four practice PDFs](../../examples/print-review/Prints/) ·
[See the numbers and marked answer](marked-answer.pdf) ·
[Check a real pedestal on two different voltages](../../examples/print-review/public-bids.md#what-voltage-goes-to-the-food-truck-pedestal)

For a calculation, ask the agent to check your setup and show the inputs
and units alongside the result. Calculators run on your computer with
Python 3.12 or newer and [uv](https://docs.astral.sh/uv/). The first run may need internet access.
A drawing question can start as soon as your app can read the PDF.
