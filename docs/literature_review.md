# Literature review (Milestone 0, revision 2)

Scope: a focused review for model design, not a systematic review. Access status for every source is
in [`source_register.md`](source_register.md). Page numbers are PDF pages of the copy read.
Only sources marked FULL or SELECTED below are summarised beyond their metadata.

**Correction to revision 1:** revision 1 described doi:10.1057/jos.2012.20 as a hybrid-simulation
reference. It is Sargent (2013), *Verification and validation of simulation models* (S2). The project
has **no** reviewed hybrid ABM–SD methodology source. That gap is recorded below.

---

## S1 — Yu, van den Berg & Yazan (2024), *Circular (de)construction matchmaking: A matter of space and time*, JIE — FULL

| Facet | What the paper states (with location) |
|---|---|
| **Research problem** | There are few industrial-symbiosis (IS) matchmaking methods for multiple deconstruction and construction projects. The spatial–temporal dynamics of projects cause poor visibility of secondary supply and demand (p1–2). Hubs are proposed to mitigate "(1) different supply–demand timing, (2) infeasible transportation ranges, and (3) unequal supply–demand quantity", citing EC 2020 (p2). There is "a lack of successful evidence" of hub effects (p2). |
| **Methodology** | ABM following the Salgado & Gilbert (2013) development steps, built in AnyLogic with GIS. Concrete is the only material. An ODD report is supplied as Supporting Information (p3–4). |
| **Agents** | Main contractors of deconstruction projects (supply) and construction projects (demand) are the agents. Agent architecture uses three simplified "shearing layers" (I stuff, II services/space plan, III site/structure/skin). Deconstruction proceeds I→II→III and construction III→II→I, which makes temporal mismatch explicit (p4). Hubs are modelled as locations/transition points, not decision-making agents (p6). |
| **Spatial constraints** | Distance along urban routes (OpenStreetMap) is a matching criterion with threshold ΔR_Distance ∈ [0, 2000] m (Table 1, p9). Deconstruction sites are scattered (divergent) while construction is concentrated (convergent) (p8; results p10). |
| **Temporal constraints** | Requests stay active for a limited **sojourn time** (uniform[1,12] months, Table 1). After sojourn expires the agent moves to the next layer, and agents may rejoin up to a maximum number of rounds (p6). The time unit is 1 month, over a 15-year horizon from 2023 (p8). |
| **Matching rule** | Threshold matching: \|R_i,k − R_j,k\| ≤ ΔR_k must hold for **all** criteria k (quantity, unit cost, distance), Eq. 1 (p5). New arrivals are matched against the waiting pool first-in–first-out (p6). After a match is determined, both parties accept (assumption list, p10). The match is a pair-level event per layer; partial quantities are not described. |
| **Hub assumptions** | Hubs (a) give longer sojourn time and (b) apply the distance threshold agent→hub instead of agent→agent, extending range. A pair must "recognize the same hub as the closest hub" (p6). Economic investment, technological feasibility, location feasibility and waste treatment are excluded (p6, p10). No hub capacity is described. The choice to use a hub is stochastic, P_Hub ~ uniform[0,0.2] (Table 1, p9). |
| **Uncertainty** | Stochastic participation (P_Circular, P_Linear) and quality expressed as the qualified share α ~ uniform[0,0.2] of quantity per layer (p8–9). Cost coefficient β ~ uniform[0.5,1] represents market dynamics (p9–10). Forecasts or information errors are not modelled. |
| **Experimental design** | Baseline dynamics with "five simulation iterations" and 95% CIs on agent-count curves (Fig. 6 caption, p12). Hub scenarios: maximum hub waiting time 6/8/10/12 months; a joint grid of direct versus hub waiting time; single-hub relocation across 5 sites; and 6 hub combinations (§5.2, p10–14). |
| **Metrics** | Successful matchmaking rate = agents matched at all three layers / total agents (footnote 2, p12); number of IS connections per hub (p14); agent counts in the program over time. |
| **Reported findings** (as stated, synthetic/case data) | Supply peaks later than demand, so most agents stay unmatched (p10). Longer waiting time raises the success rate from about 3% to up to 22% across the waiting-time grid, which the authors call "conceptual results" (p12–13). The best hub combination (hubs 1 & 3) reached 17%, and "a larger number of hubs does not necessarily contribute to a higher successful matchmaking rate" (p14). |
| **Verification & validation** | Results are described as "a preliminary evaluation that ensures the model's rationality under different scenarios" (p10). No empirical validation against observed matches is reported. Limitation 2 says "more empirical evidence needs to be collected to validate simulation results" (p15). |
| **Limitations (stated)** | (1) No consistent data source; future projects come from municipal plans that may change. (2) Agent decisions are mainly probabilistic. (3) Concrete only, without detailed material characteristics, quality or lifespans (p15). Also: longer waiting implies transaction costs not modelled (p13), and waiting may degrade quality (p14). |
| **Relevance to CircularMatch** | This is the closest domain precedent. Adopted: direct vs hub-mediated reuse, sojourn-time limits, distance feasibility, scattered supply vs clustered demand, and opposite release/need ordering as a timing-mismatch mechanism. CircularMatch extends this with things S1 explicitly excludes or does not model: hub capacity and costs, divisible partial fulfilment, forecasts with early reservation, more replications with paired comparisons, and group outcomes. Its numbers (Enschede case, months, metres, €/t) are **not** transferred. |

## S2 — Sargent (2013), *Verification and validation of simulation models*, J. Simulation — FULL

| Facet | Content (journal pages = PDF + 11) |
|---|---|
| **Problem** | How to decide whether a simulation model and its results are "correct" for a specific purpose (PDF p1). |
| **Key definitions** | Verification means "ensuring that the computer program of the computerized model and its implementation are correct". Validation means "substantiation that a model within its domain of applicability possesses a satisfactory range of accuracy consistent with the intended application" (p1). Four parts are distinguished: data validity, conceptual model validation, computerized model verification and operational validation (p3, Fig. 2). |
| **Techniques relevant here** | Comparison to other models, including analytic simple cases; data relationship correctness (e.g. inventory balance); degenerate tests; extreme-condition tests; internal validity via replications; parameter variability–sensitivity analysis; traces; face validity; structured walkthrough (p5–6). |
| **Non-observable systems** | When the system cannot be observed, "it is usually not possible to obtain an extremely high degree of confidence"; one should explore model behaviour thoroughly and compare to other valid models (p8, Table 1). |
| **Statistics** | Hypothesis tests or CIs are preferred over graphs. Simultaneous CIs via the Bonferroni inequality; replication method for data collection (p9). |
| **Documentation** | Evaluation tables per validity aspect with technique, justification, result and confidence (low/medium/high) (Fig. 7, p11). |
| **Recommended procedure** | Eight steps, including: specify the acceptable range of accuracy before development; test assumptions; face validity on the conceptual model each iteration; explore model behaviour each iteration; compare with system data if possible; document (p11). |
| **Relevance** | Provides the vocabulary and structure for `docs/verification.md`. CircularMatch's real system is **not observable** by this project. Operational validation is therefore limited to model-behaviour exploration and comparison with S1 at the level of qualitative patterns. It must not be called empirical validation. Sargent's step 1 (user agreement on the validation approach) can only be partly met: the "user" here is the owner, not industry. |

## S4 — Yu, Yazan, Junjan & Iacob (2022), review of ICT decision-support tools for construction CE, J. Cleaner Production — SELECTED

| Facet | Content |
|---|---|
| **Problem / method** | Systematic review of 62 papers (2010–2021) on ICT-based decision-support tools for construction circular economy (p1–2, §2). |
| **Modelling & simulation (§3.7, p5–6)** | M&S in this literature is mostly LCA combined with MFA, plus optimisation and multi-criteria simulation. Multi-agent simulation appears for multi-stakeholder coordination. |
| **Coordination under uncertainty (§5.2.2, p11)** | Most tools are experimental and ignore the supply–demand dynamics of secondary materials. "Waste is not produced upon demand", so supply–demand equilibria are vulnerable. There is "a significant shortage of enterprise decision support systems that can realise fast waste match-makings when circular opportunities emerge and dissolve dynamically". |
| **Behaviour (§5.3.2, p12)** | Technological viability alone does not motivate collaboration. Actors' willingness to participate and data-sharing concerns matter. |
| **Relevance** | Motivates the problem framing (uncertainty and timing, not just matching logic). It supports treating participation as a behavioural factor (optional feedback D6), not a fixed constant. It gives no parameters and no V&V method. |

## S7 — UT vacancy 2686 (CIRCULOGIC) — LANDING (not research evidence)
States the *intended* project scope: a hybrid model combining SD (material flows, inventories,
capacity, market growth) with ABM (contractors, demolition companies, suppliers, hubs, logistics
providers). Interventions named: "regional hubs, early material reservation, shared inventory and
capacity planning, standardisation, data sharing". It also mentions "conditions and tipping points",
calibration and validation with stakeholder data, and TNO impact assessment of cost, transport and
CO₂/NOx. **Use:** scoping relevance only. CircularMatch covers a subset (hubs, early reservation,
optionally information sharing). It does not do calibration, NOx or stakeholder validation.

## S6 — Bemthuis staff page — LANDING
The RE:Match.D project aims at "digital matchmaking of supply and demand" with "regional
collaboration hubs" for tracking, storage and coordination. It names barriers: "limited
coordination, poor visibility of available materials, and missing information on their quality and
origin". **Use:** these barriers motivate modelling *visibility* (announcement and forecast) and
*quality uncertainty*. The page contains no methods or results.

## S8 — Grimm et al. (2020), ODD second update — SELECTED
ODD has seven elements (Purpose and patterns; Entities, state variables and scales; Process
overview and scheduling; Design concepts; Initialization; Input data; Submodels). The update adds
design rationale and evaluation, and links to TRACE. **Use:** structure of `docs/odd_protocol.md`.
The "patterns" element matches the pattern-level plausibility checks proposed in the design (§9).

## Inaccessible (S3 thesis, S5 RE:Match.D paper)
Not reviewed. Their content may overlap with or go beyond CircularMatch's proposed extensions. No
claim is made about what they contain.

---

## Synthesis

**What the readable literature supports**
1. Timing and space are central to reuse failure. S1 models them via sojourn time, distance
   thresholds and opposite layer ordering. S4 names "opportunities emerge and dissolve dynamically"
   as an unmet decision-support need.
2. Hubs act on two dimensions: time (longer sojourn) and space (extended range). Their benefit
   depends on location, and more hubs is not necessarily better (S1).
3. Validation of a model of a non-observable, partly hypothetical system is limited to behaviour
   exploration, comparison with other models, and verification (S2).

**What no reviewed source supports, so it is an independent assumption here**
- Early reservation based on imperfect forecasts. It is named as an intervention in S7 but not
  modelled in any reviewed paper.
- Hub capacity, handling cost and storage-cost accounting (all excluded in S1).
- Divisible, partial fulfilment.
- Contractor-size fairness.
- All numerical parameters.
- The hybrid ABM–SD coupling method. No methodological hybrid-simulation source was reviewed; if
  the owner wants one, it must be found and read before claims are made.

**How CircularMatch relates to existing work.** It is best described as a *small, verified,
statistically analysed variant* of the hub-mediated dynamic matchmaking idea in S1. It adds
reservation under forecast uncertainty, finite hub capacity and costs, and group-level outcome
reporting. These are **extensions relative to S1 only**. Because S3 and S5 were not read and no
systematic search was done, **no novelty claim** is made. See `literature_to_design.md`.
