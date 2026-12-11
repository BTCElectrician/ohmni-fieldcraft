# Fictional panel schedule preview — Warehouse Phase 1, panel LP-2

Invented for this example. Produced by running `ohmni_fieldcraft.starter.panel_schedule.render_markdown_preview` against [panel-schedule-input.csv](panel-schedule-input.csv), a fictional reconstruction from the [nameplate mock](inbox/nameplate-mock.txt) used in [learning-note.md](learning-note.md). Blank, spare, space, and unreadable states, a tied 3-pole multipole group, and decimal split-circuit tags all survive unchanged;
no phase was stated on the mock, so none is shown.

- panel_id: LP-2
- location: Electrical room
- voltage_system: 208Y/120V, 3-phase, 4-wire (as supplied; not verified)
- bus_rating_amps: unknown
- main_type: MLO

| Circuit | Description | State | Poles | Multipole group | Breaker (A) | VA | Phase | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Receptacles - loading dock office | value | 1 |  | 20 |  | unknown | nameplate-mock |
| 2 |  | **blank** |  |  |  |  | unknown |  |
| 3 |  | **spare** | 1 |  | 20 |  | unknown |  |
| 4 |  | **space** |  |  |  |  | unknown |  |
| 5 | Panel label | **unreadable** |  |  |  |  | unknown | nameplate-mock |
| 6 | RTU-1 compressor | value | 3 | G1 | 50 |  | unknown | nameplate-mock |
| 8 | RTU-1 compressor | value | 3 | G1 | 50 |  | unknown | nameplate-mock |
| 10 | RTU-1 compressor | value | 3 | G1 | 50 |  | unknown | nameplate-mock |
| 12.1 | Split receptacle - dock A | value | 1 |  | 20 |  | unknown | nameplate-mock |
| 12.2 | Split receptacle - dock B | value | 1 |  | 20 |  | unknown | nameplate-mock |
