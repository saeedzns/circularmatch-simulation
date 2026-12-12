# Literature review (Milestone 0)

Status: **partial**. Access was attempted on 2026-12-12 from the project's cloud environment.
Where only a landing page or nothing was readable, this is stated explicitly. Nothing below
summarises a text that was not read.

## Access log

| Source | What was accessible | Notes |
|---|---|---|
| doi:10.1111/jiec.13503 (Journal of Industrial Ecology, Wiley) | **Nothing.** DOI resolves to onlinelibrary.wiley.com, which returned a Cloudflare bot challenge (HTTP 403). | Title, authors and content **not verified**. Owner to supply PDF or abstract if available. |
| UT research portal: "How circular construction ecosystems grow: an agent-based matchmak…" | **Nothing.** research.utwente.nl returned a Cloudflare bot challenge (HTTP 403). | Only the URL slug is known. Full title, authors, venue and content **not verified**. It *may* be the same work as the JIE DOI; this is unconfirmed. |
| people.utwente.nl/r.h.bemthuis (staff profile) | **Full public page.** | Read. Summarised below. |
| doi:10.1057/jos.2012.20 (Journal of Simulation) | **Nothing.** Resolves to tandfonline.com, Cloudflare bot challenge (HTTP 403). | Title, authors and content **not verified**. |
| USGS record + JASSS article (ODD second update) | **Abstract + citation (USGS) and full open-access text (jasss.org/23/2/7.html).** | Read the abstract and the protocol-structure sections. Not every section was read in depth. |
| mesa.readthedocs.io/stable | **Landing page** + PyPI metadata. | Latest Mesa on PyPI: 3.5.4, `requires_python >= 3.12`. The API pages are to be consulted during implementation. |

Bot-protection challenges were not circumvented.

## What each accessible source contributes

### R.H. Bemthuis, staff profile (University of Twente)
- He is an assistant professor whose stated interests include multi-agent systems, agent-based
  simulation, digital twins, logistics simulation and process mining, applied to construction sites
  and the built environment.
- The profile describes the project **RE:Match.D**, "Digital matchmaking for reverse logistics in
  regional infrastructure ecosystems". It names coordination problems that block reuse:
  "limited coordination, poor visibility of available materials, and missing information on their
  quality and origin". It also says that "Regional collaboration hubs support material tracking,
  storage, and coordination."
- It lists doctoral projects on reverse logistics for a circular built-environment value chain.
- **Adopted concepts:** digital *matchmaking* of supply and demand as the coordination mechanism;
  *regional hubs* as storage and coordination points; *visibility* of supply (information) and
  *quality information* as constraints. These motivate policies P1 (early reservation, i.e. earlier
  visibility) and P2/P3 (hubs).
- **Limitation:** a project description is not an empirical source. It gives no parameters, results
  or model details.

### Grimm et al. (2020), ODD protocol, second update. JASSS 23(2) 7, doi:10.18564/jasss.4259
- ODD has seven elements: 1 Purpose and patterns; 2 Entities, state variables and scales;
  3 Process overview and scheduling; 4 Design concepts (11 concepts); 5 Initialization;
  6 Input data; 7 Submodels.
- The update adds guidance on stating the *rationale* for design choices. It recommends summary ODDs
  with full details in supplements, and pointing readers to the relevant code. It also advocates
  standard descriptions of simulation experiments and links to TRACE for documenting model
  evaluation.
- **Adopted:** `docs/odd_protocol.md` will follow the seven elements, include the rationale for
  each, and point to the code. Model evaluation will be documented in the TRACE spirit, separating
  conceptual plausibility, verification and (not performed) empirical validation.

### Mesa documentation
- Apache-2 Python ABM framework built around `Model`, `Agent` and `AgentSet`.
- **Adopted:** Mesa 3.x as a thin agent container (see design D2). Its scheduling, data collection
  and RNG APIs will be checked against the docs at implementation time, not from memory.

## Assumptions specific to this prototype (not taken from the literature)
All numerical parameters, the synthetic region, the material categories, quality grades, the
contractor size groups, the cost and emission factors, and the four policy definitions are
modelling choices of this project. None is derived from the sources above.

## Limitations of the available literature
- The two most domain-specific sources (the JIE article and the UT matchmaking ABM) could not be
  read. The project therefore cannot claim to replicate, extend or improve on them. Any overlap
  with their design is unverified.
- The hybrid-simulation reference (JOS 2012) could not be read. Hybrid ABM/stock-flow coupling is
  designed here from first principles, and it is described modestly as a *simplified stock-flow
  layer* unless real feedback loops are implemented.

## How this project differs (claimed carefully)
Relative to what could be verified, this prototype's emphasis is methodological:
a pre-registered paired factorial experiment (reservation × hubs) on common pre-generated
scenarios; leakage-tested use of imperfect forecasts; a verification suite (mass conservation,
no future leakage); and group-level fairness and allocation explanations.
**No novelty claim is made.** The inaccessible works may already contain some or all of these
elements.

## Action for the owner
If you can download the JIE article, the UT paper or the JOS paper through your university or
library access, add the PDFs (or paste the abstracts), and this review will be updated.
