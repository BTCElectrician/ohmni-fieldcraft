# Estimate transformer voltage dip at motor start

Say “What happens when this motor starts?” The agent confirms the equipment
facts, runs the study method, and explains what else needs checking. This
estimate does not approve the motor, transformer, or start.

## Agent instructions

Read [the method and source](../knowledge/calculations/motor-start.md). Confirm
actual motor locked-rotor current in amperes, transformer rated secondary
current in amperes and impedance in percent, and each source/revision. Use the
shared transformer calculator for rated current only when its inputs and scope
are established. Never infer a locked-rotor multiplier or transformer
impedance from memory. Ask for a limit only if the user has an applicable one;
record its source, and never infer an accepted limit.

Use `fieldcraft tools motor-start` for the schema. Run `fieldcraft calculate
motor-start --input <confirmed file> --json`, then save the input, result and
readable sheet together outside this repository. The result is a preliminary
transformer-only estimate. Upstream and feeder impedance, other loads, motor
torque, starting sequence and equipment suitability remain open. Corrected or
what-if inputs get a new saved result; do not overwrite the original. Qualified
technical review and real-host acceptance are pending. If execution is
unavailable, report it; do not substitute model arithmetic.
