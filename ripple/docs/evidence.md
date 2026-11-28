# Ripple - pitch evidence (compiled 2026-11-28)

Method: web search plus page fetches, about 12 minutes. Confidence tags: **[V]** = number confirmed on the cited page by direct fetch. **[S]** = number comes from a search-result summary of that page and was not re-fetched, so open the URL and check the wording before putting it on a slide. **[WEAK]** = vendor or secondary source, old, or untraceable.

## Use these (6 strongest pitch-ready numbers)

| # | Number | Source, year | URL | Confidence |
|---|--------|--------------|-----|-----------|
| 1 | Air-conditioning is "40~60% of a building's energy consumption" in Singapore. The 2025 MSE release says it is "nearly a quarter" of household energy and "half" of building energy. | NCCS Buildings page (undated); MSE Go 25 launch, 16 May 2025 | https://www.nccs.gov.sg/singapores-climate-action/mitigation-efforts/buildings/ and https://www.mse.gov.sg/latest-news/launch-of-go25-national-movement/ | [V] |
| 2 | Raising the aircon setpoint saves "up to 12 percent for each degree raised ... from 23 to 25 C in offices" (Ngee Ann Polytechnic study). So cooling is the lever worth protecting. | MSE, Go 25 launch, 16 May 2025 | https://www.mse.gov.sg/latest-news/launch-of-go25-national-movement/ | [V] |
| 3 | Occupancy-based lighting control saves **24% on average** (best estimate). The source is a meta-analysis of 240 savings estimates from 88 papers and case studies. | Williams et al., LBNL-5095E, Sept 2011 (journal version LEUKOS, 2012) | https://eta-publications.lbl.gov/publications/meta-analysis-energy-savings-lighting-controls-commercial-buildings | [S] Best single citation for savings. It is from 2011 and simple-averaged, not weighted. |
| 4 | Occupancy-based HVAC: **10-14%** HVAC saving if occupancy is known across a building (LBNL modelling and field, 2010). A later 2-year office field study cut AHU run time by about 2 h 35 min per AHU per weekday (LBNL, 2023, Energies). | LBNL "Occupancy-Based Energy Management in Buildings" (2010); LBNL performance evaluation (2023) | https://eta-publications.lbl.gov/publications/occupancy-based-energy-management and https://eta-publications.lbl.gov/publications/performance-evaluation-occupancy | [S] The 10-14% figure is a modelled estimate. |
| 5 | Meeting rooms: industry data say nearly **40%** of booked meeting rooms are no-shows. A second claim says a room booked 80% of the time is occupied about 55%. | OfficeSpace Software blog; EG Software / UC Today (years not stated) | https://www.officespacesoftware.com/blog/empty-meeting-room/ and https://www.uctoday.com/workplace-management/understanding-the-invisible-workplace-why-meeting-room-analytics-must-go-beyond-bookings-voss-cs-0063/ | [WEAK] Vendor marketing, not traceable to a study. Do not call it a measurement. |
| 6 | PIR sensors need motion. After the timeout (typically 15-30 min) a still occupant is marked "empty". ASHRAE 90.1 caps the occupancy-sensor auto-off time at 30 min (older editions), 20 min (2016-2019), with 15 min proposed for the 90.1-2022 cycle. | Butlr blog (vendor); Leviton 90.1-2019 design guide; ASHRAE addendum 90.1-2022 "ao" | https://www.butlr.com/blog/common-problems-pir-sensors ; https://leviton.com/content/dam/leviton/lighting-controls/controls/product_documents/design_guides/ASHRAE-90-1-2019-Lighting-Control-and-Submetering-English-Design-Guide.pdf ; https://www.ashrae.org/file%20library/technical%20resources/standards%20and%20guidelines/standards%20addenda/90_1_2022_ao_20250829.pdf | [S] The PIR failure mode is well established but the timeout numbers come from vendor or secondary summaries. |

Honest framing for the pitch: "Buildings are over a fifth of Singapore's emissions and aircon is up to half of a building's energy. Rooms are empty far more than anyone measures. Our own measurement will be the one honest number." Plan to collect your own measured number: days of logged occupancy vs the timetable or booking, or PIR false-off events vs Ripple on the same room.

---

## 1. Singapore context

| Item | Number | Source, year | URL | Note |
|------|--------|--------------|-----|------|
| Buildings' share of national emissions | "over 20%" of carbon emissions (2019 profile) | BCA sustainability page, reported via search summary | https://www1.bca.gov.sg/sustainability/ | [S] The BCA SGBMP page did not state it when fetched. Verify on the sustainability page. |
| Buildings' share of electricity | "more than a third" (older BCA benchmarking report: up to 38%) | Ministerial speech (MND) and Baker McKenzie summary; BCA 2014 benchmarking | https://mnd.gov.sg/newsroom/speeches/view/speech-by-2m-indranee-rajah-at-international-green-building-conference ; https://resourcehub.bakermckenzie.com/en/resources/global-sustainable-buildings/asia-pacific/singapore/topics/energy-performance-certificates-and-minimum-energy-standards | [S] Use "over a third". 38% is a 2014 figure. A Scribd claim of about half is unreliable, do not use it. |
| Aircon share of building energy | 40-60% | NCCS Buildings page | https://www.nccs.gov.sg/singapores-climate-action/mitigation-efforts/buildings/ | [V] This is energy, not strictly electricity. |
| Typical office electricity split | cooling about 60%, mechanical ventilation 10%, lighting 15%, lifts and escalators 10%, other 5% | NCCS/BCA roadmap documents (2014-15) | https://www.nccs.gov.sg/files/docs/default-source/news-documents/roadmap_bee_20140729.pdf | [S][WEAK] Old (about 2014). Prefer the 40-60% figure above for slides. Confirm the split in the PDF before quoting. |
| Aircon share, household / building | "nearly a quarter" of household and "half" of building energy | MSE, 16 May 2025 | https://www.mse.gov.sg/latest-news/launch-of-go25-national-movement/ | [V] |
| 80-80-80 by 2030 | 80% of buildings (by GFA) green; 80% of new developments (by GFA) Super Low Energy from 2030; 80% energy-efficiency improvement (vs 2005) for best-in-class green buildings | NCCS and BCA SGBMP pages | https://www.nccs.gov.sg/singapores-climate-action/mitigation-efforts/buildings/ ; https://www1.bca.gov.sg/sustainability/sgbmp/ | [V] |
| Progress | "close to 66%" of buildings greened as of Dec 2025 | BCA SGBMP page | https://www1.bca.gov.sg/sustainability/sgbmp/ | [V] |
| Go 25 | Launched 16 May 2025 by MSE and SGBC. Set indoor aircon to 25 C or above. | MSE | https://www.mse.gov.sg/latest-news/launch-of-go25-national-movement/ | [V] |
| Go 25 saving per degree | Up to 12% per degree, 23 to 25 C, offices | MSE, 2025 (study with Ngee Ann Polytechnic) | same | [V] Note: there is no "3% per degree" in the official material. Other cited figures are 6-12% (NEA-linked) and roughly 10% per degree (>30% for 22 to 25 C) [S]. |
| Go 25 cost example | about S$6,400 a year for a 3,000 m2 office going 24 to 25 C | SGBC Go 25 page, via search summary | https://www.sgbc.sg/get-involved/go-25 | [S] |
| NTU HVAC optimisation | up to 20% energy-cost cut using low-cost sensors with CO2 as occupancy proxy; later an AI prototype claimed over 20% savings (2020) | NTU news | https://ntu.edu.sg/research/research-hub/news/detail/a-cool-way-of-saving-energy ; https://www.ntu.edu.sg/news/detail/a.i.-technology-that-cuts-energy-use-by-more-than-20-wins-top-prize-at-inaugural-innovation-challenge-byengie-ntu-singapore-and-juronghealth-campus | [S] Dated, vendor-ish claims. Shows the problem is known on campus, not a measured empty-room share. |
| NTU POWERZ app | Crowdsourced reporting of empty lecture theatres with lights on and over-cooled rooms (2015-2017) | NTU / phys.org | https://phys.org/news/2015-03-ntu-mobile-app-university-energy.pdf | [S][WEAK] Old. Useful as proof of the problem. |
| NUS UTown | SP Group piloted a digital energy portal and AI tools at NUS UTown across offices, teaching rooms and sports facilities, funded under GBIC | BCA/SP Group release | https://www1.bca.gov.sg/resources/newsroom/bca-sp-group-joint-media-release-sp-group-awarded-bca-grant-to-power-next-gen-green-buildings/ | [S] |
| SUTD | **Nothing found** about SUTD cooling empty rooms or occupancy control. Say so rather than invent it. Ask SUTD facilities for their classroom aircon schedule. | n/a | n/a | Gap |

## 2. How empty rooms really are

| Finding | Number | Source, year | URL | Note |
|---------|--------|--------------|-----|------|
| Meeting-room no-shows | "nearly 40%" of booked rooms | OfficeSpace Software blog | https://www.officespacesoftware.com/blog/empty-meeting-room/ | [WEAK] Vendor, no method. |
| Booked vs actual | room booked 80% of the time runs about 55% occupied | UC Today / EG Software | https://www.uctoday.com/workplace-management/understanding-the-invisible-workplace-why-meeting-room-analytics-must-go-beyond-bookings-voss-cs-0063/ | [WEAK] Secondhand, could not trace the original. |
| "Zombie meetings" | Density tracked one San Francisco conference room for 6 months; peak was 15 people | Density blog | https://www.density.io/blog/zombie-meetings-waste-money | [WEAK] Single room, vendor. |
| Desks booked but empty | about 34% of monitored desk events were empty-but-booked | Aalto University study, via search summary | (search result; find original) | [WEAK] Desks, not rooms. |
| University classroom time utilisation | Iowa Fall 2025: about 36% overall time utilisation; about 63% of stations in use when a general classroom is occupied. Denver: classrooms about 52% occupied, average 26 h/week. Typical targets: 67-71% time, 65-67% seat fill. | University of Iowa; University of Denver; Oregon; Minnesota | https://provost.uiowa.edu/sites/provost.uiowa.edu/files/2026-04/Additional_Facts_Classroom_Utilization.pdf ; https://du.edu/sites/default/files/2024-10/utilizationanalysis.pdf ; https://cpfm.uoregon.edu/2023-classroom-utilization-report | [S] US schedule-based data, not Asia and not sensor-measured. Gives a defensible "rooms are scheduled only about a third to half of available hours" point. |
| Asia / Singapore measured utilisation | **Not found** in this search. | | | Gap. Your own pilot measurement is the answer. |

## 3. Savings from occupancy-based control

| Study | Result | Source, year | URL | Note |
|-------|--------|--------------|-----|------|
| LBNL lighting-controls meta-analysis | Occupancy 24%, daylighting 28%, personal tuning 31%, institutional tuning 36%, combined 38%. Based on 240 estimates from 88 papers. | Williams et al., LBNL-5095E, 2011 | https://eta-publications.lbl.gov/publications/meta-analysis-energy-savings-lighting-controls-commercial-buildings | [S] **Best single citation.** Old but the standard reference. |
| LBNL occupancy-based HVAC | 10-14% HVAC reduction possible when occupancy is known building-wide | LBNL / UC Merced final report, 2010 | https://eta-publications.lbl.gov/publications/occupancy-based-energy-management | [S] Modelling-based, first-year report. |
| LBNL field evaluation, office | Weekday AHU run time down 2 h 35 min per AHU; simulated 6.1% annual whole-building saving when fully occupied | Energies, 2023 | https://eta-publications.lbl.gov/publications/performance-evaluation-occupancy | [S] Measured in the field; the 6.1% is a simulation. |
| PNNL parametric study | Occupancy-based HVAC gives net savings and short payback in hotels, but **may not be cost-effective in offices and schools because sensors are expensive** | PNNL / Applied Energy, 2023 | https://www.pnnl.gov/publications/adopting-occupancy-based-hvac-controls-commercial-building-energy-codes-analysis-cost | [S] This helps Ripple: the cost barrier is the opening for a S$6-class sensor. |
| GSA case study | About 37% combined expected, HVAC about 14% | GSA/CBP case study | (via search summary) | [WEAK] Projection, not verified result. |

## 4. The PIR problem

| Claim | Evidence | Source | URL | Note |
|-------|----------|--------|-----|------|
| PIR needs motion; still people are marked empty | Multiple sources. TI app note describes a rotating-mirror workaround to simulate motion. | TI SLLA603; Butlr; US patent 9310253 | https://ti.com/lit/pdf/slla603 ; https://www.butlr.com/blog/common-problems-pir-sensors | [S] Qualitative. No false-off rate measured. |
| Typical timeouts | Field-configurable from 30 s to 30 min or more | PNNL-32659 | https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-32659.pdf | [S] |
| Code limits | ASHRAE 90.1: 30 min (older), 20 min (2016-2019), 15 min proposed in a 2022-cycle addendum. Occupancy sensors required in classrooms (with exceptions), conference and meeting rooms, break rooms. | Leviton 90.1-2019 guide; ASHRAE addendum | see item 6 above | [S] Secondary and vendor summaries. Read the actual 90.1 text. |
| Singapore Green Mark timeouts | **Not found.** I did not confirm a Green Mark 15-20-30 minute requirement. | | | Gap. Check BCA Green Mark 2021 technical guide. |
| People disable or override | PNNL says failed systems are "often intentionally disabled"; vendor blogs say occupants override. | PNNL-32659 | same | [S] **No quantified override rate found.** |
| Cost of fixing it | Dual-tech (PIR plus ultrasonic) "almost completely eliminated" the false-off complaint, but costs more | CSE Magazine, lighting control basics | https://www.csemag.com/articles/lighting-control-basics-occupancy-and-vacancy-sensors-explained | [S] Weakens the "PIR cannot do it" claim: dual-tech and mmWave already fix stillness. |
| Energy wasted by long timeouts | **No sourced figure.** Reason it yourself: a 20 min timeout means up to 20 min of full cooling and lighting after each departure. | | | Gap. Measure it in your pilot. |

## 5. Competitor table

Prices are rough and from search summaries unless stated. Check before showing.

| Option | Rough unit cost | Detects | Key limitation | Privacy | Does it already do what Ripple does? |
|--------|----------------|---------|----------------|---------|-------------------------------------|
| PIR | a few S$ to tens | Motion | Misses still people; timeouts waste energy | Good | No, this is the baseline. |
| Ultrasonic / dual-tech | higher than PIR (cost gap "small and diminishing") | Micro-motion, still people | Commissioning, false-ons from airflow | Good | Partly: fixes stillness, ceiling-mounted, line-of-sight. |
| mmWave radar: HLK-LD2410 | about US$3-6 street (LCSC about US$3-4.5 in volume); US$14-19 retail on Newegg | Moving and static presence | Line-of-sight, short range, a separate sensor in every room; breathing claim unverified | Good (no images) | **Yes, mostly.** Strongest competitor on cost and function. Source: https://www.atomic14.com/esp32/sensors/hlk-ld2410/ , https://www.lcsc.com/product-detail/C5183133.html |
| mmWave: Aqara FP2 | about US$70-110 (UK GBP54-83; US$71 low) | Multi-person zones, fall detection | Consumer, Wi-Fi 2.4 GHz, up to about 40 m2 room | Good | **Yes** for homes. Source: https://9to5toys.com/?p=999980 |
| CO2-based occupancy | about tens of S$ | Occupancy trend | Slow (minutes), diluted by ventilation | Good | No, slow. NTU used it (see section 1). |
| Cameras / people counters | tens to hundreds of S$ | Count, location | Privacy, consent, PDPA risk | Poor | Yes functionally; privacy is the objection. |
| BLE / phone geofencing (Sensibo, Google Home) | app or hub dependent | Phone presence | Needs a phone and an opt-in; misses guests | Medium | No: it tracks people, not rooms. |
| Booking systems | software | Booking intent | Ghost bookings (about 40% [WEAK]) | Good | No: tracks intent, not presence. |
| Wi-Fi sensing: Cognitive Systems "WiFi Motion" | software licensed through ISPs and AP makers; 37 service providers by Feb 2021 | Motion via CSI | Motion-level in consumer deployments; software sold to OEMs | Good | **Yes in principle.** Source: https://wifinowglobal.com/news-and-blog/breakthrough-in-wi-fi-sensing-37-service-providers-deploy-cognitives-wi-fi-motion/ |
| Plume Motion Aware | subscription | Motion in the home | Home security, not building efficiency | Good | Partly. Source: https://www.nexttv.com/news/plume-showcases-wi-fi-motion-detection-tech-at-ces |
| Comcast WiFi Motion / Xfinity Shield | bundled | Motion | Intruder detection | Good | Partly. Source: https://theregister.com/security/2026/08/19/comcast-gives-its-wi-fi-motion-detector-a-security-makeover/5289572 |
| Origin Wireless, Signify/WiZ SpaceSense | **Not verified.** My search returned nothing for either. | | | | Gap: do not claim anything about them until checked. |
| Espressif esp-csi / esp-radar / esp_wifi_sensing | free, open source | Presence and motion on the ESP32 family incl. S3 | Older esp-radar notes said the presence algorithm was "not ideal"; the newer component adds on-site training | Good | **Yes, this is the base layer you build on.** Source: https://github.com/espressif/esp-csi , https://components.espressif.com/components/espressif/esp_wifi_sensing/versions/0.1.1~3/readme |
| ESPectre (open source) | free | Motion via CSI, Home Assistant | **Its own README says it reports "no motion" if you sit perfectly still, like a PIR.** Presence detection is a roadmap item. | Good | Partly: it is motion, not stillness. Source: https://github.com/sunbox/espectre |
| Academic ESP32 breathing | n/a | Respiration of a stationary person | JCDE paper reports 91-99% breath-rate accuracy; single-antenna ESP32 is sensitive to user location; an open-source ESP32-S3 project admits it fails on someone still and holding their breath | Good | Supports the claim but only in lab conditions. Sources: https://academic.oup.com/jcde/article/9/3/992/6590610 , https://arxiv.org/pdf/2604.20397 |

**Honest summary for judges.** A mmWave module (LD2410) already detects still people for about US$4-6 per room. Ripple's real differences are: (a) no new sensor, it reuses the Wi-Fi radio, so a node is a firmware change on a board you may already have, (b) it works non-line-of-sight through partitions, (c) one pair of devices covers an area. Claim (b) and (c) are plausible but must be shown in your own test. Do not say "no existing product detects still people".

## 6. Standards

| Item | Detail | Source | URL | Note |
|------|--------|--------|-----|------|
| IEEE 802.11bf-2025 | "Amendment 4: Enhancements for Wireless LAN Sensing". Approved 28 May 2025, published 26 Sept 2025. Modifies MAC and PHY for sensing in licence-exempt bands 1 GHz to 7.125 GHz and above 45 GHz. Standardises the measurement report; algorithms stay vendor-specific. | IEEE standards page, via search summary | https://standards.ieee.org/ieee/12207/10365/ | [S] Resellers show conflicting dates (AFNOR says Jan 2025). Trust IEEE. |
| What it enables | Sensing without a dedicated radar chip; interoperable sensing across vendors' APs and devices | arXiv overview | https://arxiv.org/pdf/2310.17661 | [S] |
| Consumer/enterprise AP news 2025-26 | Comcast folded its Wi-Fi motion feature into Xfinity Shield (Register, 19 Aug 2026). Beyond that I did not find 2026 enterprise AP product news. | The Register | https://theregister.com/security/2026/08/19/comcast-gives-its-wi-fi-motion-detector-a-security-makeover/5289572 | [S] Gap on enterprise APs. |

Important caveat: the ESP32-S3 does **not** implement 802.11bf. Ripple uses the ESP32's existing CSI API (Wi-Fi 4 / 802.11n class). 802.11bf is a standards tailwind, not something your prototype uses.

## 7. Who runs it after the pilot

| Path | What | Fit and caveat | URL |
|------|------|----------------|-----|
| BCA Green Buildings Innovation Cluster (GBIC 2.0) | Demonstration scheme: building owners and developers can get up to 70% funding for demonstrating innovative energy-efficient tech. Consortium led by ESD consultant with a technology provider. First GBIC 2.0 demo recipient: South Beach Tower, up to S$1.6m. Owners must report energy data to BCA. | Realistic for a campus or building owner as the sponsor; a student team is the technology provider and needs a consultant partner. Check current terms. The GBIC FAQ mentions a separate small-scale test-bedding scheme (details not found). Contact BCA_GBIC@bca.gov.sg per search summary. | https://www1.bca.gov.sg/sustainability/green-buildings-innovation-cluster-gbic-programme/ ; https://www1.bca.gov.sg/docs/default-source/docs-corp-public/gbic-demo-scheme.pdf ; https://www1.bca.gov.sg/buildsg/buildsg-transformation-fund/green-buildings-innovation-cluster-gbic-programme/past-and-open-calls-under-gbic |
| SG Eco Fund (MSE) | Sprout category up to S$30,000 (windows through the year; last closes 31 Dec); Main category above S$30,000 (closes 31 Aug). Application form changed 1 May 2026. | Fits a community or campus sustainability project. A third-party summary says building works are not eligible costs and projects should not receive other government funding, so a sensor-only retrofit may fit but confirm eligibility. Not clearly an energy-efficiency-in-buildings fund. | https://www.mse.gov.sg/sgecofund/apply ; https://www.mse.gov.sg/sgecofund/fund-info |
| Campus sustainability / facilities office (SUTD first) | Pilot in a few SUTD rooms; facilities own the aircon schedule and BMS. No SUTD programme found, so this is a proposal, not an existing channel. | Cheapest first step; produces the measured number GBIC would want. | n/a |

## Gaps to close before judging

1. A measured number from your own rooms (still-person false-off rate for PIR vs Ripple; minutes of aircon run while empty).
2. Green Mark timeout requirement, SUTD facts, an Asian measured utilisation figure.
3. Origin Wireless and Signify SpaceSense, left unverified.
4. Open the [S] URLs and confirm the exact figures before they go on a slide.
