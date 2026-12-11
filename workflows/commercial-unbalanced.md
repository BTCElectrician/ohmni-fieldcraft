# Study unbalanced commercial loads and a neutral

Say “Check the phase loads and neutral for this commercial service.” The agent
first looks in the job's drawing log, current one-line and load schedules,
equipment records and existing studies for the topology, voltage, load facts
and applicable authorized references. It names the source and revision it
found, preserves conflicts, and asks about the facts that remain uncertain;
the electrician does not need to retype values already in the job files.

This bounded study handles a three-phase four-wire ABC wye with confirmed line-to-line and line-to-neutral voltages. Each simultaneously applicable lighting, receptacle or equipment load is a separately sourced line-to-neutral or line-to-line **fundamental** apparent VA, phase connection, displacement power factor and leading/lagging direction. Demand treatment and continuous classification must be established and confirmed, not inferred from occupancy or socket count. Account for every served load; unsupported special loads hold the study. Use a separate input per connection, including each component of three-phase equipment only if independently established.

If a load's category, demanded fundamental VA, demand source, phase connection,
fundamental power factor or reactive direction is unknown, record it as
unknown; the whole fundamental study is held until the required load facts
are established. Do not relabel connected schedule VA as demanded fundamental
VA or guess unity power factor from a panel schedule.
The tool does not reconcile conflicting source documents. Leave disputed facts
unknown, or label separate runs as conditional scenarios; their arithmetic
does not establish which source is correct.

For phase conductor load floors, supply independently established conservative phase harmonic-current bounds; zero needs affirmative evidence. For the neutral candidate, separately establish the applicable code minimum and all sizing, grounding, reduction, terminal and correction requirements using your authorized adopted reference. Supply a defensible conservative neutral harmonic-current bound, candidate ampacity and the applicable corrections. The unreduced largest line-to-neutral load bound and separately calculated continuous/noncontinuous neutral vector bound conservatively retain continuous treatment. An optional 2023 220.61(B)(2) reduction applies only to the separately established and confirmed eligible portion above 200 A after the 220.61(C) prohibitions are checked. If the supplied unreduced baseline is below the conservative phase and harmonic bound, the comparison is held until their relationship is established; the bound is not substituted for the sourced code calculation. The tool does not infer eligibility, reconstruct a code table, or infer harmonics from total kVA. If these sizing facts are unknown it provides the supported fundamental phasors and holds the affected comparison. Do not confuse neutral current at one assumed simultaneous design point with the NEC calculated neutral load.

The conservative baseline screen can also hold valid values based on a
different method; it does not establish that the source is wrong. Identifying
and excluding the prohibited three-wire and nonlinear portions is a separate
source question; a harmonic allowance does not establish that exclusion.
If no reduction is needed, a separate unreduced study can still use the
conservative bound; retain the earlier source question with its held result.

Enter a conductor-count factor as a decimal, such as `0.80` for 80%; the tool
rejects count factors above 1. This bound does not establish which factor
applies. Temperature correction has its own sourced basis and can exceed 1.

Run `commercial-unbalanced-2023` using confirmed inputs. Review per-phase fundamental currents, conservative upper-bound phase floors, neutral fundamental and the separately sourced candidate comparison. Save paired result, input and sheet outside the toolkit and rerun changes into new folders. Qualified technical review, utility capacity, protection, grounded-conductor installation, unmodeled topologies and field acceptance remain separate.
