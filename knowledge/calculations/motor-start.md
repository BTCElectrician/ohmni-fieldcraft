# Preliminary transformer motor-start estimate

[Schneider Electric FAQ FA102209](https://www.se.com/ca/en/faqs/FA102209/),
last modified 2025-12-15 and read 2026-11-08, gives a preliminary estimate of
transformer voltage drop as locked-rotor current divided by transformer rated
secondary current, multiplied by transformer impedance percentage. The source
addresses Schneider low-voltage transformers; verify its applicability to the
actual equipment. It discusses a typical voltage-drop target, but this tool
never adopts a default target. It takes an explicitly sourced project limit
only when supplied.

This transformer-only approximation does not model supply or conductor
impedance, other connected loads, starting sequence, motor torque or starter
behavior. It is not a complete starting study or equipment approval. Confirm
locked-rotor current rather than assuming a multiplier. Results use 80-digit
decimal arithmetic, round to 12 decimal places half up for reporting, and
compare against any limit before display rounding. Qualified technical review
and native-host acceptance are pending.
