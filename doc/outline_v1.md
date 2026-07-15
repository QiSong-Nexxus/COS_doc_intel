# Data Center Site Feasibility Assessment — Outline & Question List

*Derived from: Project Rendezvous CIM (May 2026), Project Condor GTM, Project Scale GTM, Project Tiger GTM. Version 3 — pending review by Tony.*
*All questions are generalized and project-agnostic.*

**Answer Mode key:**
- `lookup` — answer exists verbatim in a single source document; extract and quote directly
- `synthesis` — answer requires combining facts across multiple documents or sections, or involves analytical judgment

**Data Source key:**
- `vendor document` — project-specific evidence expected from the seller, developer, utility, consultant, or data room
- `web search` — public evidence expected from government, regulatory, market, mapping, or infrastructure sources
- `other` — analysis, calculation, expert judgment, or stakeholder input not expected from a single document or web source

**Web Link key:**
- `sample link` — placeholder link for questions currently assigned to `web search`
- `N/A` — web collection is not assigned to the question

---

## Section 1: Site Overview

*What this section covers: The fundamental facts about the site that orient a prospective buyer — what is being offered, where it is, how large it is, and what the seller has already done. This is the foundation every other section builds on.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 1.1 | What is the site's address, GPS coordinates, county, and state? | Factual | Text | vendor document | N/A | lookup |
| 1.2 | What is the total gross acreage, how many distinct parcels or campuses comprise the site, and what is the net developable acreage per parcel after accounting for wetlands, floodplain, easements, and infrastructure reservations? | Factual | Text | vendor document | N/A | lookup |
| 1.3 | Is the site part of an existing industrial park, special economic zone, or planned development? If so, what are the implications for entitlements and infrastructure? | Factual | Text | vendor document | N/A | lookup |
| 1.4 | What is the current ownership structure? Who is the landowner, and what is their relationship to the seller/developer? | Factual | Text | vendor document | N/A | lookup |
| 1.5 | What transaction structure is being offered (fee simple sale, build-to-suit, joint venture, partnership)? | Factual | Text | vendor document | N/A | lookup |
| 1.6 | What preliminary feasibility work has the seller completed prior to marketing — studies, permits, utility agreements, and reports? *(Detailed DD completion status tracked in §16.)* | Factual | Text | vendor document | N/A | synthesis |
| 1.7 | What is the maximum theoretical data center capacity (MW connected load) the site can support across all parcels? | Factual | Both | vendor document | N/A | synthesis |
| 1.8 | What are the nearest comparable or competing data center campuses, and how far are they from the site? | Factual | Text | web search | sample link | lookup |
| 1.9 | What are the key regional connections — interstates, commercial airports, seaports — and their distances from the site? | Factual | Both | web search | sample link | lookup |
| 1.10 | For each parcel comprising the site: what is the parcel ID, owner entity, ownership status (owned outright vs. under option), and acreage? | Factual | Text | vendor document | N/A | lookup |
| 1.11 | If some parcels are under option rather than fee simple, what is the option assignment mechanism — how does the buyer acquire the optioned parcels, and is there an exclusivity period? | Factual | Text | vendor document | N/A | lookup |

---

## Section 2: Regional & Economic Context

*What this section covers: The macro case for why this geography is compelling for data center development — market momentum, incentives, workforce, and regional positioning relative to competitors and infrastructure.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 2.1 | What state and/or local tax incentives are available for data center development? What are the qualifying criteria, and what is the legislative authorization? | Factual | Text | web search | sample link | lookup |
| 2.2 | What recent data center investment activity has occurred in the state or region, signaling market momentum? | Factual | Text | web search | sample link | lookup |
| 2.3 | What is the broader market narrative for why this geography is attractive for data center development (power availability, land cost, connectivity, climate)? | Judgment | Text | web search | sample link | synthesis |
| 2.4 | Where is the primary construction and operations workforce expected to come from? What is the workforce risk and how is it being mitigated? | Judgment | Text | web search | sample link | synthesis |
| 2.5 | What is the nearest major metropolitan area? What relationship does it have to the site in terms of workforce, market, and logistics? | Factual | Both | web search | sample link | lookup |
| 2.6 | What relevant data center campuses exist in the region (hyperscaler, colocation, edge)? How does this site compare in terms of geography, scale, and power availability? | Comparative | Both | web search | sample link | synthesis |
| 2.7 | Are there any competing sites in the same utility service territory that could reduce available power for this site? | Judgment | Text | vendor document | N/A | synthesis |

---

## Section 3: Jurisdictional & Entitlements

*What this section covers: The regulatory and permitting landscape governing what can be built, at what scale, and through what approval process. This section determines whether the proposed development is legally achievable and on what timeline.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 3.1 | Who is the authority having jurisdiction (AHJ)? What are the primary permitting agencies for land use, building, and environmental approvals? | Factual | Text | web search | sample link | lookup |
| 3.2 | What is the site's current zoning designation? Is it consistent across all parcels? | Factual | Text | vendor document | N/A | lookup |
| 3.3 | Is "data center" an explicitly permitted use under current zoning? If not, what is the formal pathway to approval (similar use determination, conditional use permit, variance, rezoning)? Has the AHJ provided written confirmation? | Factual | Text | vendor document | N/A | lookup |
| 3.4 | Is a utility substation an explicitly permitted use? Is onsite energy generation (natural gas, battery, etc.) permitted or conditional? Has the AHJ confirmed these determinations in writing? | Factual | Text | vendor document | N/A | lookup |
| 3.5 | What are the applicable setbacks (front, side, rear), maximum lot coverage, and floor area ratio (FAR) requirements? | Factual | Text | web search | sample link | lookup |
| 3.6 | What is the maximum permitted building height? Does the proposed multi-story DC design require a variance or special approval? | Factual | Text | web search | sample link | lookup |
| 3.7 | Are there any overlay districts affecting the site (e.g., highway corridor overlay)? What constraints do they impose, and do they apply to all parcels? | Factual | Text | web search | sample link | lookup |
| 3.8 | What is the site plan review and entitlement process (steps, decision-makers, public hearing requirements)? What is the estimated timeline? | Factual | Text | web search | sample link | lookup |
| 3.9 | What landscaping, buffer, and screening requirements apply, particularly relative to adjacent residential or commercial uses? | Factual | Text | web search | sample link | lookup |
| 3.10 | What parking requirements apply to the proposed use? Is there a mechanism to have these reviewed and approved concurrently with the site plan? | Factual | Text | web search | sample link | lookup |
| 3.11 | Are FAA notification requirements triggered by the proposed building heights? What are the findings? | Factual | Text | web search | sample link | lookup |
| 3.12 | What is the adjacent zoning and current land use on all sides of the site? Are there any incompatible adjacent uses that could create permitting challenges or community opposition? | Judgment | Both | web search | sample link | synthesis |
| 3.13 | Are there any active development agreements, covenants, or REA (Reciprocal Easement Agreements) affecting the site? What do they require or restrict? | Factual | Text | vendor document | N/A | lookup |
| 3.14 | What is the status of community engagement and organized opposition, if any? Have neighboring property owners, civic groups, or local officials raised concerns about the proposed development? | Judgment | Text | web search | sample link | synthesis |
| 3.15 | What is the full land use approval roadmap for the conditional use permit (CUP) or equivalent process? What supplemental studies are required (environmental impact, fiscal impact, acoustic, traffic impact, groundwater, decommissioning plan)? | Factual | Text | vendor document | N/A | synthesis |
| 3.16 | What post-occupancy or ongoing regulatory obligations will the operator be required to fulfill (e.g., annual noise monitoring reports, water usage reporting, community access/tours)? | Factual | Text | web search | sample link | lookup |
| 3.17 | What are the decommissioning requirements imposed by the jurisdiction — is a financial assurance instrument (bond, letter of credit) required, in what amount, and how is it enforced? | Factual | Text | web search | sample link | lookup |

---

## Section 4: Site Conditions & Constraints

*What this section covers: The physical realities of the land — what constrains where and what can be built, what the ground conditions are, how the site is accessed, and what infrastructure reservations must be made within the footprint.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 4.1 | For each parcel, how is the non-developable area broken down — what acreage is lost to wetlands, floodplain, easements, and infrastructure reservations respectively? | Factual | Both | vendor document | N/A | lookup |
| 4.2 | What site access exists or is planned? Is access via public ROW, fee simple ROW, or easement? Is any new ROW acquisition required? | Factual | Both | vendor document | N/A | lookup |
| 4.3 | What easements encumber the site (transmission lines, pipelines, railroad ROW, utility corridors)? Where are they located, and how do they constrain the development footprint? | Factual | Both | vendor document | N/A | lookup |
| 4.4 | What is the extent and location of wetlands on the site? What is their permit status — are they excluded from the development footprint, mitigated, or subject to a pending determination? *(ACOE permit details in §5.)* | Factual | Both | vendor document | N/A | lookup |
| 4.5 | Is an ALTA survey available? If not, what risks does this create regarding unknown easements or encumbrances? | Factual | Text | vendor document | N/A | lookup |
| 4.6 | What does available geotechnical data indicate about soil types and bearing capacity? Are these adequate for multi-story DC construction, or will additional investigation be required? | Judgment | Text | vendor document | N/A | synthesis |
| 4.7 | What does available geotechnical data indicate about groundwater depth? What dewatering requirements does this create for underground construction elements? | Factual | Text | vendor document | N/A | lookup |
| 4.8 | What topographic features are present? Are significant grading or cut-and-fill operations anticipated? What is the estimated grading volume? | Factual | Both | vendor document | N/A | lookup |
| 4.9 | Has a traffic impact analysis (TIA) been conducted? What are its conclusions regarding site access adequacy and required improvements? | Factual | Text | vendor document | N/A | lookup |
| 4.10 | What acreage is reserved within each parcel for utility substations, stormwater management facilities, and any onsite generation plant? | Factual | Both | vendor document | N/A | lookup |
| 4.11 | Are there any abandoned or legacy infrastructure encumbrances on the site (decommissioned pipelines, historic easements, old utility corridors)? What is their status and how do they constrain the development footprint? | Factual | Both | vendor document | N/A | lookup |
| 4.12 | Are there significant slopes on the site? How do they affect the developable footprint, and what site preparation costs do they imply? | Factual | Both | vendor document | N/A | lookup |

---

## Section 5: Environmental

*What this section covers: Environmental conditions, permits, and risks that could constrain development, trigger regulatory review, or create cost and schedule exposure — including flood risk, wetlands, contamination, ecological factors, noise, and climate/weather hazards.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 5.1 | What FEMA flood zone designations apply to each parcel? Does the proposed development footprint fall within any Special Flood Hazard Area (SFHA)? | Factual | Both | web search | sample link | lookup |
| 5.2 | Where a SFHA exists on or adjacent to the site, has a Base Flood Elevation (BFE) been established? Does the jurisdiction impose development standards for SFHA that affect building design or grading? | Factual | Text | web search | sample link | lookup |
| 5.3 | What is the overall natural hazard risk profile of the site (composite risk score)? What specific hazards are most elevated? | Factual | Both | web search | sample link | synthesis |
| 5.4 | What is the extent of regulated wetlands on the site? Is an ACOE individual wetland permit in place, and what does it authorize and limit? *(Physical location and footprint constraint covered in §4.)* | Factual | Text | vendor document | N/A | lookup |
| 5.5 | What is the status of the Phase I Environmental Site Assessment (ESA)? Were any Recognized Environmental Conditions (RECs) identified? | Factual | Text | vendor document | N/A | lookup |
| 5.6 | How current is the Phase I ESA? What site activities have occurred since its completion, and do they create a risk of new RECs? | Judgment | Text | vendor document | N/A | synthesis |
| 5.7 | Have threatened or endangered (T&E) species been identified in the project area through desktop review or field survey? Is a formal survey recommended prior to construction? | Factual | Text | vendor document | N/A | lookup |
| 5.8 | Are there any historical landmarks or cultural resources on or near the site that could trigger Section 106 review or construction restrictions? | Factual | Text | web search | sample link | lookup |
| 5.9 | What is the air quality attainment status for criteria pollutants? What air permitting pathway is anticipated for the site's proposed uses? *(Gas generation facility permit timeline covered in §7.)* | Factual | Text | web search | sample link | lookup |
| 5.10 | Are there noise ordinance restrictions applicable to the site that could affect mechanical equipment operations (cooling systems, backup generators)? | Factual | Text | web search | sample link | lookup |
| 5.11 | What severe weather hazards are present in the region (hurricane, tornado, extreme wind, ice storm, flooding, wildfire)? What design mitigations are proposed to make the DC facility resilient to these hazards? | Judgment | Text | web search | sample link | synthesis |
| 5.12 | Has an acoustic or noise baseline study been conducted? What does it establish as the baseline ambient noise level, and what does it imply for the noise signature the facility will be permitted to add? | Factual | Text | vendor document | N/A | lookup |

---

## Section 6: Grid Power

*What this section covers: The single most critical feasibility factor for a data center site — whether adequate grid power is available, on what timeline, at what cost, through what process, and with what reliability.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 6.1 | Who is the electric utility provider for this site? Is the site within a regulated utility territory or a competitive market? | Factual | Text | web search | sample link | lookup |
| 6.2 | What total MW of connected load has been requested in the interconnection application? | Factual | Text | vendor document | N/A | lookup |
| 6.3 | What MW capacity has been confirmed as available, and what is the confirmed delivery schedule (dates and MW per tranche)? | Factual | Text | vendor document | N/A | lookup |
| 6.4 | What is the current status of the interconnection/system study — submitted, in progress, or completed? What are the study results? | Factual | Text | vendor document | N/A | lookup |
| 6.5 | What collateral does the utility require (form, amount per tranche, posting schedule)? What are the financial consequences of exiting at each stage? *(This is the authoritative source for LOC amounts referenced in §11 and §12.)* | Factual | Text | vendor document | N/A | lookup |
| 6.6 | What are the key steps and typical timeline for the utility's large-load interconnection process, from initial application through contract execution? | Factual | Both | web search | sample link | synthesis |
| 6.7 | What is the applicable rate schedule name for large-load customers and its key structural components (energy charge basis, demand charge, access charge)? *(Cost-per-kWh analysis and load-factor modeling covered in §15.)* | Factual | Text | web search | sample link | lookup |
| 6.8 | What grid redundancy does the site have — how many nearby generation sources and transmission paths serve the area? | Judgment | Both | vendor document | N/A | synthesis |
| 6.9 | What is the risk that power is unavailable at the required timeline, quantity, or cost? What factors could cause delays or reductions? | Judgment | Text | vendor document | N/A | synthesis |
| 6.10 | Is there a pathway to accelerate power delivery through direct end-user negotiation with the utility? What would this require? | Judgment | Text | vendor document | N/A | synthesis |
| 6.11 | What are the estimated capital costs for the substation, transmission, and distribution infrastructure required to serve the site? Who bears these costs? | Factual | Text | vendor document | N/A | lookup |
| 6.12 | What is the regulatory hierarchy for power delivery to this site (e.g., ISO → generation cooperative → transmission cooperative → retail utility)? How does each layer in the stack affect the interconnection process, cost, and timeline? | Factual | Text | web search | sample link | synthesis |
| 6.13 | If multiple interconnection options or delivery points exist, what are the MW, estimated cost, and projected in-service timeline for each option? Which is recommended and why? | Comparative | Text | vendor document | N/A | synthesis |
| 6.14 | Does the transmission line routing from the grid to the site require any third-party easements? What is the status of easement acquisition? | Factual | Both | vendor document | N/A | lookup |
| 6.15 | Is there a pathway to procure power via direct generation — as an independent power project, PPA, or ESSA — rather than through the standard utility tariff? What are the economics, timeline, and regulatory requirements for this approach? | Judgment | Text | vendor document | N/A | synthesis |

---

## Section 7: Onsite / Natural Gas Generation

*What this section covers: The viability of behind-the-meter (BTM) onsite generation as a supplement or alternative to grid power — relevant when grid power is constrained in timing, cost, or availability.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 7.1 | Has a natural gas (or other fuel) onsite generation feasibility study been conducted? What are its primary conclusions regarding viability? | Factual | Text | vendor document | N/A | lookup |
| 7.2 | What gas transmission infrastructure is available in proximity to the site? What is the distance to the nearest mainline, and are existing laterals available? | Factual | Text | vendor document | N/A | lookup |
| 7.3 | What generation technology is proposed (engine/turbine type, model, rated capacity per unit, heat rate)? What is the total installed capacity (MWe), unit count and MW per tranche, and redundancy design (N+X)? Why was this technology selected? | Factual | Text | vendor document | N/A | lookup |
| 7.4 | What is the estimated capital cost (ROM) for the first generation tranche? What accuracy level does this estimate carry? | Factual | Text | vendor document | N/A | lookup |
| 7.5 | What is the estimated operating cost per kWh on a gas-cost-only basis? What are the primary cost drivers (fuel price basis, heat rate, transport tariff)? *(Grid vs. gas cost comparison covered in §15.)* | Factual | Text | vendor document | N/A | lookup |
| 7.6 | Where is the proposed generation facility sited? Is it within the DC development footprint or on adjacent acreage? Does it compete with DC building area? | Factual | Both | vendor document | N/A | lookup |
| 7.7 | What environmental permits are anticipated for the generation facility (air permit type, issuing agency)? How do permitting timelines relate to equipment procurement and construction sequencing? | Judgment | Text | web search | sample link | synthesis |
| 7.8 | What is the timeline from project decision to first power delivery for each generation tranche? | Factual | Text | vendor document | N/A | lookup |
| 7.9 | How does onsite generation interact with grid power — bridge, permanent supplement, or full alternative? | Judgment | Text | vendor document | N/A | synthesis |
| 7.10 | What is the gas supply contract structure (firm vs. interruptible, volume, contract term, pricing basis)? | Factual | Text | vendor document | N/A | lookup |
| 7.11 | What is the risk that gas supply could be reserved by a competing project? What is the mitigation? | Judgment | Text | vendor document | N/A | synthesis |
| 7.12 | How does the carbon intensity (CI) of the proposed onsite gas generation compare to the regional grid? What are the implications for the buyer's sustainability commitments? | Comparative | Text | web search | sample link | synthesis |
| 7.13 | What is the recommended power strategy — utility-only grid power, onsite generation only, or a utility-plus-onsite hybrid — and what are the cost, timeline, and risk tradeoffs of each? | Comparative | Text | other | N/A | synthesis |

---

## Section 8: Fiber & Telecommunications

*What this section covers: The connectivity infrastructure available to the site — fiber routes, carrier diversity, distances, costs, and strategic positioning relative to cable landing stations and major network hubs.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 8.1 | What fiber carriers are accessible from or proximate to the site? | Factual | Both | web search | sample link | lookup |
| 8.2 | How many distinct fiber route options have been identified? What is the distance and estimated construction cost for each? | Factual | Both | vendor document | N/A | lookup |
| 8.3 | What are the key strengths and limitations of each route (path diversity, carrier age/condition, ROW type, construction complexity)? | Comparative | Text | vendor document | N/A | synthesis |
| 8.4 | What long-haul fiber backbone infrastructure runs proximate to the site (corridor names, carriers present)? | Factual | Both | web search | sample link | lookup |
| 8.5 | What cable landing stations (CLS) are accessible from the site, and by what routes? What are the distances? | Factual | Both | web search | sample link | lookup |
| 8.6 | Is there meaningful path diversity among the identified routes, or do multiple routes share significant physical overlap? | Judgment | Both | vendor document | N/A | synthesis |
| 8.7 | Have formal conversations or negotiations with carriers been initiated to confirm availability, pricing, and construction timelines? | Factual | Text | vendor document | N/A | lookup |
| 8.8 | What major network destinations are reachable from the site's fiber routes? How does this affect its attractiveness to hyperscale and HPC customers? | Judgment | Text | web search | sample link | synthesis |

---

## Section 9: Water & Wastewater

*What this section covers: The availability, capacity, and future expansion potential of water supply and wastewater treatment — critical for cooling system design and operational viability at scale. Includes municipal supply, groundwater alternatives, and onsite treatment where municipal systems are unavailable.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 9.1 | What is the current potable water supply source, infrastructure size, and currently available capacity (MGD)? | Factual | Both | vendor document | N/A | lookup |
| 9.2 | What is the current sanitary sewer connection point and available treatment capacity? | Factual | Text | vendor document | N/A | lookup |
| 9.3 | Are there planned expansions to water supply or wastewater treatment capacity? What are the capacity additions, funding status, and projected in-service dates? | Factual | Both | vendor document | N/A | lookup |
| 9.4 | What is the preferred cooling strategy (air-cooled, water-cooled, hybrid)? How does the local climate influence this choice? *(Technical cooling topology spec covered in §10.)* | Judgment | Text | other | N/A | synthesis |
| 9.5 | What is the estimated water consumption at the primary MW build-out scenario? Does current and planned supply support this? | Factual | Text | vendor document | N/A | synthesis |
| 9.6 | What is the estimated water consumption at the maximum site capacity scenario? Is additional supply infrastructure required? | Factual | Text | vendor document | N/A | synthesis |
| 9.7 | Is reclaimed or reuse water available from the municipality? What is its quality, volume, and suitability for cooling use? | Factual | Text | vendor document | N/A | lookup |
| 9.8 | What stormwater management approach is proposed (number of basins, detention/retention, regulatory requirements)? What acreage is required? | Factual | Text | vendor document | N/A | lookup |
| 9.9 | What are the fire flow requirements, and does existing infrastructure meet them based on available flow test data? | Factual | Text | vendor document | N/A | lookup |
| 9.10 | What is the wastewater discharge strategy for cooling water blowdown? Are any additional permits required? | Factual | Text | vendor document | N/A | lookup |
| 9.11 | If groundwater is the primary or supplemental water source: has a feasibility study been completed? What is the estimated sustainable daily withdrawal volume, and what regulatory process is required (pilot well program, aquifer testing, well depletion agreement with neighboring users)? | Factual | Text | vendor document | N/A | lookup |
| 9.12 | If municipal sewer service is unavailable, what onsite wastewater treatment approach is proposed? What state and interstate regulatory approvals are required (e.g., state DEP, river basin commission)? What treatment technology is applicable given the proposed cooling system type? | Factual | Text | vendor document | N/A | lookup |
| 9.13 | Is aquifer recharge being considered as a strategy to reduce net groundwater withdrawal and satisfy regulatory requirements? What is the proposed approach and its feasibility? | Judgment | Text | other | N/A | synthesis |

---

## Section 10: Conceptual Campus Design & Technical Basis of Design

*What this section covers: The developer's conceptual vision for how the site would be developed as a data center campus — the test fit, technical assumptions, and resulting capacity — which forms the basis for MW projections, cost estimates, and schedule.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 10.1 | What is the total MW connected load planned per parcel/campus, and the aggregate across all parcels and scenarios? | Factual | Both | vendor document | N/A | lookup |
| 10.2 | What is the estimated IT load capacity at the assumed PUE? What PUE was used and why? | Factual | Text | vendor document | N/A | synthesis |
| 10.3 | What building configuration is assumed (number of stories, footprint, admin/support area, loading dock)? | Factual | Both | vendor document | N/A | lookup |
| 10.4 | What acreage is allocated for utility substations per campus? | Factual | Both | vendor document | N/A | lookup |
| 10.5 | What acreage is allocated for stormwater detention per campus? | Factual | Both | vendor document | N/A | lookup |
| 10.6 | What average rack density (kW/rack) is assumed? What workload types does this support? | Factual | Text | vendor document | N/A | lookup |
| 10.7 | What electrical topology is assumed (distribution voltage, busway type, minimum amperage, redundancy tier)? | Factual | Text | vendor document | N/A | lookup |
| 10.8 | What cooling topology is assumed (cooling medium, primary equipment type, redundancy tier)? *(Cooling strategy rationale covered in §9.)* | Factual | Text | vendor document | N/A | lookup |
| 10.9 | What is the MW ramp schedule — when does the first building deliver, and at what increment does capacity grow? | Factual | Text | vendor document | N/A | lookup |
| 10.10 | Are there any site-specific constraint updates (wetland boundary changes, Clean Water Act reinterpretations, easement modifications) that change the available test fit area? | Judgment | Text | vendor document | N/A | synthesis |

---

## Section 11: Cost Estimates

*What this section covers: The capital required to develop the site as a data center campus — broken down by category, phased by milestone, and accompanied by accuracy caveats and exclusions.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 11.1 | What are the major cost line items and their estimated values (site prep, shell, MEP fit-out, design/engineering, buyer diligence)? | Factual | Text | vendor document | N/A | lookup |
| 11.2 | What is the estimated land purchase cost, or is it TBD subject to negotiation? | Factual | Text | vendor document | N/A | lookup |
| 11.3 | What accuracy level do the estimates carry? What firm or methodology was used? | Factual | Text | vendor document | N/A | lookup |
| 11.4 | What costs are explicitly excluded from the current estimate (fiber, offsite water/sewer, final utility LOC)? | Factual | Text | vendor document | N/A | lookup |
| 11.5 | Are separate cost models available for different end-use scenarios (cloud vs. HPC)? How do they differ? | Comparative | Text | vendor document | N/A | synthesis |
| 11.6 | What are the key assumptions that, if changed, would most significantly affect the estimate? | Judgment | Text | vendor document | N/A | synthesis |
| 11.7 | What financial penalties apply if a buyer exits after committing at various stages, including land deal penalties beyond the utility LOC forfeiture covered in §6? | Factual | Text | vendor document | N/A | lookup |

---

## Section 12: Development Schedule

*What this section covers: The timeline from initial buyer engagement through first data center power-on — milestones, gating dependencies, scenario variants, and financial commitments at each stage.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 12.1 | What are the key development milestones from LOI through first DC power-on, in sequence? | Factual | Text | vendor document | N/A | lookup |
| 12.2 | What is the critical path? Which milestone most constrains the overall schedule? | Judgment | Text | vendor document | N/A | synthesis |
| 12.3 | What is the earliest possible first DC RFS date, and what conditions must be met to achieve it? | Factual | Text | vendor document | N/A | synthesis |
| 12.4 | How many schedule scenarios are presented? What are the key differences in investment approach, cost timing, and first-power outcome? | Comparative | Text | vendor document | N/A | synthesis |
| 12.5 | Must the land transaction close date be synchronized with utility process milestones? What is the consequence of misalignment? | Judgment | Text | vendor document | N/A | synthesis |
| 12.6 | When do DC design, sitework, and vertical construction begin in each scenario? | Factual | Text | vendor document | N/A | lookup |
| 12.7 | What financial commitments are required at each milestone, and what are the forfeiture conditions? *(LOC amounts sourced from §6.5.)* | Factual | Text | vendor document | N/A | lookup |
| 12.8 | What offsite work is not yet incorporated into the schedule, and what is the risk from this omission? | Judgment | Text | vendor document | N/A | synthesis |
| 12.9 | How does the utility interconnection timeline gate the overall development schedule? | Judgment | Text | vendor document | N/A | synthesis |
| 12.10 | What is the estimated buyer due diligence period duration, and how is it positioned relative to utility milestones? | Factual | Text | vendor document | N/A | lookup |

---

## Section 13: Risk Assessment

*What this section covers: A structured log of all identified risks across every assessment category — capturing the condition, the risk it creates, the potential impact, severity, and available mitigations.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 13.1 | What risks have been identified in the Regional & Economic category? For each: condition, risk created, potential impact, severity, mitigation. | Factual | Both | vendor document | N/A | synthesis |
| 13.2 | What risks have been identified in the Jurisdictional category? (Same structure.) | Factual | Both | vendor document | N/A | synthesis |
| 13.3 | What risks have been identified in the Site Conditions & Constraints category? | Factual | Both | vendor document | N/A | synthesis |
| 13.4 | What risks have been identified in the Environmental category? | Factual | Both | vendor document | N/A | synthesis |
| 13.5 | What risks have been identified in the Utilities category (grid power, NG generation, fiber, water, wastewater)? | Factual | Both | vendor document | N/A | synthesis |
| 13.6 | Which risks are classified as medium or high severity and must be prominently disclosed? Provide full details for each. | Judgment | Both | vendor document | N/A | synthesis |
| 13.7 | Are there any risks that currently have no identified mitigation path? | Judgment | Text | vendor document | N/A | synthesis |
| 13.8 | What due diligence documents are missing, outdated, or not yet available? What risk does each gap create? | Judgment | Text | vendor document | N/A | synthesis |
| 13.9 | For risks classified as low or mitigated: what specific evidence or actions support that classification? | Judgment | Text | vendor document | N/A | synthesis |
| 13.10 | Have any risks evolved or worsened since the original assessment (time elapsed, site activity, regulatory changes)? | Judgment | Text | vendor document | N/A | synthesis |

---

## Section 14: Site Expansion Potential

*What this section covers: The ability to scale the site beyond the primary development footprint — adjacent land under option or common ownership, incremental MW capacity available, and the terms required to secure that expansion potential.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 14.1 | Is there adjacent land that could expand the site's total developable acreage? Who owns it, and what is the current state of control (owned, optioned, or identified but unsecured)? | Factual | Both | vendor document | N/A | lookup |
| 14.2 | For each expansion parcel: what is the parcel ID, owner entity, acreage, diligence completed to date, and current status? | Factual | Text | vendor document | N/A | lookup |
| 14.3 | What additional MW of connected load capacity could the expansion land support? | Factual | Text | vendor document | N/A | synthesis |
| 14.4 | What incremental power infrastructure would be required to serve the expansion parcels? | Factual | Text | vendor document | N/A | synthesis |
| 14.5 | What are the terms or conditions that must be met to secure the expansion parcels (option price, exercise timeline, contingencies)? | Factual | Text | vendor document | N/A | lookup |
| 14.6 | What constraints — physical, regulatory, or infrastructure — could limit the usability of the expansion land, and how do they compare to the primary site? | Judgment | Both | vendor document | N/A | synthesis |

---

## Section 15: Financial & Energy Cost Analysis

*What this section covers: The buyer's forward-looking energy cost and return profile — projected power costs at various utilization levels, net present value of energy expenditure, and levelized cost comparison between grid and onsite generation alternatives.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 15.1 | What is the applicable utility rate structure for large-load customers? How does the all-in cost per kWh vary by load factor (e.g., at 50%, 75%, 90% utilization)? *(Rate schedule name and structure identified in §6.7; full cost modeling done here.)* | Factual | Text | vendor document | N/A | synthesis |
| 15.2 | What are the projected all-in energy costs ($/kWh or $/MWh) at each modeled utilization level, and what assumptions drive them (rate escalation, demand charge, fuel adjustment)? | Factual | Text | vendor document | N/A | synthesis |
| 15.3 | What is the NPV of projected energy costs over a 5-year and 10-year horizon at the base utilization scenario? | Factual | Text | other | N/A | synthesis |
| 15.4 | What is the levelized cost of energy (LCOE) for grid-sourced power vs. onsite generation, on a comparable basis? *(Gas opex per kWh sourced from §7.5; grid rate from §6.7/§15.1.)* | Comparative | Text | other | N/A | synthesis |
| 15.5 | What are the key model assumptions (escalation rate, capacity factor, capital cost of generation, discount rate)? How sensitive is the LCOE comparison to each? | Judgment | Text | other | N/A | synthesis |
| 15.6 | What financial threshold — power cost per kWh or all-in LCOE — has the buyer indicated as acceptable for this site type? How does the projected cost compare? | Judgment | Text | vendor document | N/A | synthesis |

---

## Section 16: Open Items & Pre-Closing Action Tracker

*What this section covers: The current state of completion of the due diligence program — what is done, what is in progress, what has not yet started, and which open items are on the critical path to a closing decision or power contract.*

| # | Question | Type | Source | Data Source | Web Link | Answer Mode |
|---|---|---|---|---|---|---|
| 16.1 | Which diligence workstreams have been completed? What documents have been delivered and accepted? *(Seller's pre-market work summarized in §1.6; this tracks formal DD delivery status.)* | Factual | Text | vendor document | N/A | lookup |
| 16.2 | Which diligence workstreams are currently in progress? What are the expected delivery dates and current blockers? | Factual | Text | vendor document | N/A | lookup |
| 16.3 | Which diligence workstreams have not yet been initiated? | Factual | Text | vendor document | N/A | lookup |
| 16.4 | For each open item: is it the seller's responsibility to deliver pre-close, the buyer's responsibility pre-close, or the buyer's responsibility post-close? | Factual | Text | vendor document | N/A | synthesis |
| 16.5 | What are the formal closing conditions — which open items must be resolved before closing can occur? | Factual | Text | vendor document | N/A | synthesis |
| 16.6 | Which open items are on the critical path to executing the power contract or committing to the utility interconnection? | Judgment | Text | vendor document | N/A | synthesis |
| 16.7 | Are there any open items that could result in a material change to the site's assessed MW capacity, cost estimate, or schedule if the finding is unfavorable? | Judgment | Text | vendor document | N/A | synthesis |

---

## Cross-Section Dependencies

- **12.3** (earliest first-power date) depends on **6.3** (confirmed utility delivery schedule) and **7.8** (NG first-power timeline): the schedule's critical path runs through whichever power source is available earliest.
- **12.7** (financial commitments at milestones) depends on **6.5** (utility LOC requirements): LOC amounts and forfeiture terms originate in the utility contract.
- **10.1–10.9** (conceptual campus design) depends on **4.1–4.12** (site conditions) and **5.1–5.4** (floodplain/wetland constraints): the test fit MW totals and substation acreage are only valid within the constraint envelope these sections define.
- **9.4–9.6** (water demand) depends on **10.7–10.8** (cooling topology): the assumed cooling strategy directly determines how much water the site needs at scale.
- **11.1–11.7** (cost estimates) depends on **12.1–12.10** (schedule): LOC posting timing, land close, and construction sequencing determine when capital is deployed.
- **13.6** (notable risks for disclosure) synthesizes inputs from all preceding sections and cannot be answered by any single section agent alone — this is a synthesis step.
- **15.3–15.4** (NPV and LCOE analysis) depends on **6.7** (rate schedule), **7.5** (gas opex), and **10.1** (total MW build-out): these inputs determine the energy cost model's outputs.
- **16.6** (critical path open items) depends on **6.4** (interconnection study status) and **12.2** (overall schedule critical path): an open diligence item is only critical-path if it gates a milestone that constrains first power.
- **14.3** (expansion MW capacity) depends on **6.13** (multiple interconnection options) and **10.1** (primary site MW): the utility's total confirmed capacity determines how much power is available for expansion beyond the primary build-out.
- **7.13** (recommended power strategy) depends on **6.3** (grid power availability and timeline), **7.8** (NG generation timeline), and **15.4** (LCOE comparison): the strategy recommendation requires integrating availability, timing, and cost from all three inputs.
