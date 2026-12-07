# Reviewer 6 (clinical accuracy), round 16, v0.36.1 to v0.54.0

Scope: `git diff 79b6da4..21e121a`, the clinical content. That means the ten v0.53 cases (src/engine.js:5443–5577), their drugs, procedures and harm reasons; the owner's Nov 30 calls (v0.37–v0.39); the follow-up on the pericarditis STEMI mimic; the v0.51 EMTALA and insurance teaching; and the arrest content touched in this range. Scratch scripts are in `scratchpad/r16/r6/`. a.js plays each case with chosen orders through `signOrders` and reads the order log. b.js reads door vitals. c.js forces arrests and reads the rhythm and cause. g.js reads the results text. f.js counts arrivals across levels. All references are cited from memory, without web access: ATLS 10th ed., AHA ACLS/PALS 2020, Brain Trauma Foundation 4th ed., ATA 2016 thyroid guideline, Endocrine Society 2016 adrenal insufficiency guideline, Wilderness Medical Society 2019 heat and cold guidelines, ACSM 2023 exertional heat illness, ACOG Practice Bulletin 222 (2020), NHLBI 2014 sickle cell guideline, Goldfrank's 11th ed., Sinert et al. 2017 (icatibant RCT), and 42 CFR 489.24 (EMTALA).

## 1. Verdict

**Fix R6.16-01 before shipping to `main`.** Most of the ten new cases are clinically right. The vitals are physiologic, the stories are classic, the harm reasons no longer name the diagnosis, and the key drugs are right for thyroid storm, eclampsia, acute chest syndrome, heat stroke and epidural hematoma. The worst error is in the scoring. In the two new cases where the airway is the threat (epidural hematoma with a falling GCS, and angioedema of the tongue), the game scores intubation as "no sign it's needed, and it carries real risk". It can then harm the patient (−25) and add an M&M line. That teaches the opposite of ATLS. The other problems are smaller but real:
- A drug with a negative RCT is the only accepted answer for angioedema.
- An adrenal crisis from steroid withdrawal shows hyperkalemia.
- Symptomatic hypoglycemia can be left untreated with no penalty.
- Cooling and warming are scored the wrong way round in three places.

The owner's Nov 30 calls are implemented as he wrote them. All four round-15 pericarditis findings are fixed. The EMTALA teaching is accurate.

## 2. Score: 6/10

## 3. Findings, worst first

### R6.16-01 · High · Intubation is scored as an unneeded, harmful order in epidural hematoma and ACE-inhibitor angioedema
- **Where:** src/engine.js:2096 (`HARM.intub = [0.3, 25, 'had a complication from an intubation they didn’t need']`), 2224–2226 (any treatment outside `R.tr` and `R.ok` costs −3, and with a `HARM` entry it goes to "unsafe"), 2276–2283 (`harmCheck`). Case data at 5477 (`edh`, `tr: ['meds']`) and 5529 (`angio`, `tr: ['meds']`). Neither case has an `ok: ['intub', 'vent']`.
- **What is wrong:**
  - **Epidural hematoma.** The patient is "hard to wake", has a blown pupil and RR 10, with Cushing vitals (HR 56, BP 174/96). On arrival they drift to HR 50, BP 189/100, RR 9. ATLS and Brain Trauma Foundation guidance call for a definitive airway at GCS ≤ 8, with a falling GCS, or when the airway can't be protected. The airway should be secured before the CT or the OR.
  - **Angioedema.** The patient has a swollen tongue and a thick voice. The case's own text says "get ready for a hard airway" (`why`) and "planning an awake fiberoptic intubation early" (pitfall).
  - **What the game does instead.** The player who secures the airway gets the order flagged on the spot: "Can hurt them: Intubation (no sign it's needed, and it carries real risk)". It counts as an extra order and an unneeded harmful order. 30% of the time it then does −25 care, +10 legal and an M&M line ("had a complication from an intubation they didn’t need").
  - **Why it matters.** Students learn not to intubate a herniating head injury or a closing airway. For an EM and paramedic audience, that is the most dangerous possible lesson.
- **How verified:** a.js. `edh + intub`: "6 orders signed … Can hurt them: Intubation (no sign it's needed…)", extra 1, unneeded 1. `angio + intub`: the same. `angio + intub − icatibant`: intubation is flagged unsafe and icatibant is listed as missing.
- **Fix:**
  - Add `ok: ['intub', 'vent']` to `edh` and `angio`. Better, put `intub` in `edh.tr`: hard to wake, RR 10 and a blown pupil means GCS ≤ 8.
  - For `angio`, keep intubation optional but never unsafe. If the case worsens (`crash`), make it required.
  - Sweep every case for the same pattern: an altered or airway-threatened patient whose `tr` and `ok` lack `intub`. Candidates in this batch: `heat` (combative, GCS low), `bbod` ("slow to answer", shock) and `eclampsia` (post-ictal). For these, intubation should be "fine", not harm.
  - Add a rule test: in `edh` and `angio`, intubation never lands in `ordLog.unsafe`.
- **Effort:** S (an hour with the sweep and test).

### R6.16-02 · Medium · Angioedema: icatibant is the only accepted drug, although the phase 3 RCT was negative
- **Where:** src/engine.js:5529–5535 (`rx: { meds: ['icatibant'] }`, `rxn: 'icatibant'`, the `why` text), 5451 (the drug), rules28.js.
- **What is wrong:**
  - **The evidence.** For ACE-inhibitor angioedema, icatibant is off-label. A small phase 2 trial (Baş et al., NEJM 2015) was positive. The larger multicentre RCT (Sinert et al., J Allergy Clin Immunol Pract 2017) and another negative trial (Straka 2017) found no benefit over placebo. Current practice and ACEP-oriented reviews make airway assessment and readiness the core of care. Stopping the ACE inhibitor comes next. Bradykinin-directed drugs (icatibant, C1-esterase inhibitor, ecallantide) and FFP are optional, unproven adjuncts that many EDs do not stock.
  - **What the game teaches.** "Stop the lisinopril, give icatibant", and it marks the player wrong ("missing: Medications (icatibant)") for not giving it. The real priorities (the airway, calling anesthesia or ENT, watching for progression) are not scored at all. The consult is `icu`.
- **How verified:** Code read. a.js: dropping icatibant leaves "Medications (icatibant)" missing.
- **Fix:**
  - Make the airway the scored action. Either add an airway-team consult (anesthesia or ENT, if a specialist exists), or score a visible "airway ready" step.
  - Make icatibant (and FFP, if added) a reasonable add-on (`also`) rather than the required fill. Or accept the observe-and-airway-plan path as complete.
  - Reword the `why` and pitfall: "No drug reliably reverses it. Watch the airway, stop the ACE inhibitor, and have the team ready to intubate awake. Icatibant or fresh frozen plasma may be tried."
- **Effort:** S–M.

### R6.16-03 · Medium · Adrenal crisis from stopping prednisone shows hyperkalemia, and the lesson teaches that pattern
- **Where:** src/engine.js:5498–5507 (`adrenal`: "On prednisone for years for lupus; ran out a week ago", `bmp: 'Na 126, K 5.8 …'`, why: "Low sodium, high potassium and a low sugar in someone off long-term steroids").
- **What is wrong:**
  - **The physiology.** Long-term exogenous glucocorticoids suppress the hypothalamic–pituitary axis. Withdrawal causes secondary (or tertiary) adrenal insufficiency. Aldosterone is regulated by renin and angiotensin and stays intact, so hyperkalemia is characteristically absent. Hyperkalemia with hyponatremia points to primary adrenal failure (Addison's, adrenal hemorrhage). This is a classic board discriminator (Endocrine Society 2016).
  - **What the case does.** It pairs the steroid-withdrawal history with K 5.8. The `why` then teaches "high potassium … in someone off long-term steroids" as the pattern. The pitfall adds that hydrocortisone "replaces the salt hormone, which dexamethasone doesn't". That point matters in primary failure. In this patient it doesn't.
- **How verified:** Code read. The review packet docs/clinical-review/endo.md:111 shows the same values.
- **Fix:** Pick one:
  - (a) Keep the steroid-withdrawal story and set K to about 4.3. Keep Na 126 (cortisol deficiency causes SIADH-like hyponatremia) and glucose 58. Reword the `why` to "low sodium and a low sugar".
  - (b) Make it primary adrenal failure (a known Addison's patient with vomiting who missed hydrocortisone and fludrocortisone, plus hyperpigmentation) and keep K 5.8.

  Either way, add to the pitfall: "draw a cortisol with the first labs if it won't delay the hydrocortisone".
- **Effort:** S.

### R6.16-04 · Medium · Symptomatic hypoglycemia can be left untreated: dextrose is optional in adrenal crisis (glucose 56) and beta-blocker overdose (glucose 60)
- **Where:** src/engine.js:5503 (`adrenal`: `also: ['dexa', 'd50', 'ondan']`), 5555 (`bbod`: `also: [... 'd50' ...]`). Neither `tr` requires the dextrose.
- **What is wrong:**
  - **The patients.** Both are altered, both are in shock, and both have a fingerstick in the mid-50s to 60. Hypoglycemia below 70 in an altered patient is treated at once (ADA level 1 to 2, every ACLS and PALS secondary survey). The adrenal `why` itself says "hydrocortisone … saline, and dextrose".
  - **The scoring.** The textbook key for `adrenal` is `ns, hydrocort` and scores clean with no dextrose. `bbod` scores clean on glucagon plus norepinephrine with no dextrose.
  - **Why it matters.** The game requires the fingerstick (the owner's call) but not acting on the result. That rewards the "test, then ignore" error.
- **How verified:** a.js. `adrenal` with the key orders: extra 0, missing none. `adrenal + d50`: Dextrose filed under "fine".
- **Fix:** Require dextrose when the case's glucose is below 70. A generic rule is safest: if `res.gluc` or the bedside glucose reads < 70, add a required `meds` group `['d50']`, or a dedicated `gluc` treatment. Apply it to `adrenal` and `bbod`, and check `hypogly` and older cases for consistency.
- **Effort:** S–M.

### R6.16-05 · Medium · Cooling and warming are scored the wrong way round
- **Where:** src/engine.js:5465 (only `needle` gets a `HARM` entry; rules28.js:7 asserts that `cool` and `warm` are never harms), 5488/5494 (`storm.tr: ['meds', 'fluids']`, while the `why` says "fluids and cooling"), 5462 (`cool` is labelled "Rapid cooling (cold-water immersion)").
- **What is wrong:**
  - **Hypothermia, cooled.** "Rapid cooling (cold-water immersion)" on a 30 °C (86 °F) patient with HR 42 costs only −3 as an "extra". Cold-water immersion of a moderately hypothermic patient drives the core temperature down and triggers VF. That is a lethal error (WMS 2019), worse than the needle the game does count as a harm.
  - **Heat stroke, warmed.** Active rewarming of a 105.4 °F heat-stroke patient is also only an "extra".
  - **Thyroid storm, cooled.** At 104.2 °F the case's own `why` prescribes "cooling". Ordering cooling is flagged as an extra order. Separately, cold-water immersion is the wrong method for storm. External cooling (ice packs, cooling blankets) plus acetaminophen is standard (ATA 2016).
- **How verified:** a.js. `hypotherm + cool`: extra 1, unneeded 0. `heat + warm`: extra 1, unneeded 0. `storm + cool`: extra 1.
- **Fix:**
  - Add case-specific harms: cooling in `hypotherm` and warming in `heat` are unsafe, with their own `CONTRA_WHY`-style reasons, and neither names the diagnosis.
  - Rename `cool` to "Rapid cooling (cold water, ice packs, fans)", or add `ok: ['cool']` to `storm`. Or take "and cooling" out of the storm `why`.
  - Change the rules28.js assertion to "harm only where the temperature goes the wrong way".
- **Effort:** S.

### R6.16-06 · Low · Hypothermia is not flagged as abnormal, and the vitals text drops the temperature
- **Where:** src/engine.js:1352–1359 (`flags.temp = v.temp >= 100.4`; the text shows Temp only if flagged or ≥ 99.5).
- **What is wrong:**
  - In the vitals row, 86 °F renders in normal colour. In `v.text` (and anything built on it) the temperature is left out entirely ("HR 34, BP 87/52, RR 9, SpO2 95%").
  - The same blind spot hides hypothermia in sepsis (< 96.8 °F, a SIRS and qSOFA-era criterion) and in elderly falls.
  - The defining vital sign of a v0.53 case is the one vital not marked abnormal.
- **How verified:** b.js: `hypotherm … red {"temp":false}`, and the text has no Temp. src/ui.js:842 shows the value without the `vbad` class.
- **Fix:** `temp: v.temp >= 100.4 || v.temp < 96.8` for adults (< 96.8 or ≥ 100.4 for children too), and show Temp in `text` when it is flagged.
- **Effort:** S. Check golden.js for moved fingerprints.

### R6.16-07 · Low · Beta-blocker overdose: glucagon is mandatory, and high-dose insulin is only optional
- **Where:** src/engine.js:5555 (`rx: { meds: ['glucagon'] … }`, `insreg` and `insdrip` under `also`).
- **What is wrong:**
  - **The evidence.** Toxicology practice (Goldfrank's; the 2017 CCB consensus, which most toxicologists extend to beta blockers) now treats high-dose insulin euglycemia as first-line for beta-blocker or CCB shock with myocardial dysfunction. Glucagon has weak evidence, vomiting and tachyphylaxis.
  - **The scoring.** A player who goes straight to HIE plus dextrose plus norepinephrine is marked "missing: glucagon".
  - **A smaller point.** The pearl "a low sugar after an overdose: a beta blocker" overstates hypoglycemia in an adult metoprolol overdose. It is mainly a propranolol and paediatric finding. The CCB contrast (hyperglycemia) is still a fair teaching point.
- **How verified:** a.js: `bbod + insdrip − glucagon` shows "Medications (glucagon)" missing.
- **Fix:** Use `req: { meds: [['glucagon', 'insdrip', 'insreg']] }`, so either fills it, with dextrose required with insulin (see R6.16-04). Soften the pearl to "often a low sugar (especially propranolol or in children)".
- **Effort:** S.

### R6.16-08 · Low · Heat stroke: acetaminophen is scored "fine" although the pitfall says fever medicines don't work
- **Where:** src/engine.js:566 (`NEVER_WRONG = new Set(['ondan', 'apap'])`), 5516 (heat `contra: ['ibu', 'ketor']` only), and the pitfall "Fever medicines don’t work: this isn’t a fever".
- **What is wrong:** Antipyretics are ineffective in heat stroke, and acetaminophen may worsen the heat-related liver injury (ACSM 2023, WMS 2019). The game already overrides `NEVER_WRONG` for `apapod` (acetaminophen there is unsafe). In heat stroke it lists acetaminophen under "fine", which contradicts its own lesson.
- **How verified:** a.js: `heat + apap` gives fine ["Acetaminophen"].
- **Fix:** Add `apap` to `heat.contra`, with the reason "it won't bring this temperature down, and the liver is already strained". At minimum, make it an extra.
- **Effort:** S.

### R6.16-09 · Low · Hypothermia: atropine is scored as a harm that "can hurt them"
- **Where:** src/engine.js:5526 (`contra: ['atropine']`), 5573.
- **What is wrong:** In hypothermic bradycardia, atropine is ineffective (AHA 2010/2020 special circumstances; WMS 2019). It is not harmful. The harm penalty is the same as for a real contraindication: −20 care, +10 legal, an M&M line at severity 55 and a red toast "can hurt". The game's own reason says only "answers to rewarming, not atropine". `bbod` lists atropine as fine for a beta-blocker-induced slow heart. The difference is defensible, but the hypothermia penalty is out of proportion.
- **How verified:** a.js: `hypotherm + atropine` lands in "Can hurt them".
- **Fix:** Make it an extra ("won't help") rather than `contra`. Or keep `contra` with a reason that names a real risk, if the owner wants one.
- **Effort:** S.

### R6.16-10 · Low · The new cases have no cause in the arrest model, so a stabbed-chest tension pneumothorax arrests mostly in VF with "no clear cause"
- **Where:** src/engine.js:2479–2483 (`TRAUMA_CASES`, `CAUSE_OF`), 2492–2506 (`codeCause` falls back to `'look'`; `codeRhythm` gives VF 40% of the time, and for these ids 5 of 6).
- **What is wrong:**
  - **Tension pneumothorax.** If the patient arrests, the code is not a traumatic arrest: there is no decompression card and no hemorrhage card. The rhythm is usually VF, so the first card is "shock". ATLS and the 2020 ACLS special circumstances put decompression first in a traumatic arrest. `ptx` already maps to `'tension'`, but the new `tension` case doesn't.
  - **The other new cases** also fall back to "look":
    - `hypotherm`: no cold-specific card. The ERC withholds epinephrine below 30 °C and limits shocks to 3; the AHA says "reasonable to consider".
    - `eclampsia` at 34 weeks: no left uterine displacement and no perimortem cesarean at 4–5 minutes (AHA 2020 maternal arrest).
    - `bbod`: no toxin card.
    - `heat`: no cooling during CPR.
  - Arrests in the room are uncommon (the paths at 3949, 3978 and 3996 are the waiting room and bleeds), hence Low.
- **How verified:** c.js forces `toArrest`. Every new case returns cause `look`, and the rhythm is VF in 5 of 6 seeds. `tension` is not a trauma code.
- **Fix:**
  - Add `tension` to `CAUSE_OF` as `'tension'`, or to `TRAUMA_CASES` (penetrating trauma). Add `bbod: 'tox'` if a toxin card exists, otherwise `'look'` is acceptable.
  - Consider `CODE_CAUSE` cards for cold and for maternal arrest.
  - Extend lintCode to warn when an ESI 1 case has no cause.
- **Effort:** M for new cards, S for the mapping.

### R6.16-11 · Low · A stab wound under the left nipple without a required FAST
- **Where:** src/engine.js:5470 (`need: { n: [], ok: ['cxr', 'fast', …] }`), with tamponade among the wrong answers.
- **What is wrong:** A wound under the left nipple is in the cardiac box. ATLS requires an eFAST in penetrating chest trauma. The case is right that decompression comes first and needs no test, and the FAST shouldn't delay it. A hypotensive patient with a cardiac-box wound still needs the pericardial view once decompressed. As written, the student learns that the exam is the whole workup for a precordial stab.
- **Fix:** Require `fast` (it is a 2-minute bedside test that doesn't delay the needle), or move the wound to the lateral chest ("a stab wound in the left side, under the armpit").
- **Effort:** S.

### R6.16-12 · Low · Acute chest syndrome: a male patient's results say "her usual 8.5"
- **Where:** src/engine.js:5562 (`sickle` has no `sex`), 5564 (`cbc: '… Hgb 6.4 (her usual 8.5) …'`, `find.lab` and `plain`).
- **How verified:** g.js: `sickle M 20 … "WBC 18.2, Hgb 6.4 (her usual 8.5), platelets 210"`. docs/clinical-review/heme.md:11 shows the same.
- **Fix:** Write "(usual 8.5)", or give the text a pronoun.
- **Effort:** S.

### R6.16-13 · Low · The thyroid storm harm reason names the organ
- **Where:** src/engine.js:5571 (`storm.asa: 'aspirin frees more thyroid hormone into the blood'`).
- **What is wrong:** CLAUDE.md says a `CONTRA_WHY` "must never name a diagnosis the player hasn't made". The toast fires at signing, which comes before the diagnosis call. "Thyroid hormone" all but gives the answer (and the history and goiter already point there). rules28.js checks only for the literal "thyroid storm". The hypothermia reason ("a slow heart from cold") is borderline, but the temperature is on the monitor.
- **Fix:** "aspirin can push more of a hormone into the blood and make the fever and heart rate worse". Extend the test to forbid the organ word for `storm`.
- **Effort:** S.

### R6.16-14 · Low · The Payer side penalises the safe discharge its own rule asks for
- **Where:** src/engine.js:133–175 (`PAY_RISK`, `SW_HOURS`, `socialWork`, `payAudit`), 3723.
- **What is wrong:**
  - **The audit works against the rule.** Social work is required before an uninsured or Medicaid discharge (otherwise it counts as harm). It takes 20 minutes, sees one patient at a time, and only from 09:00 to 17:00. The equity audit then flags the shift if those same patients' mean exam-to-leave time is more than 45 minutes over everyone else's. A player who does the right thing for several such patients builds the gap the audit punishes.
  - **Unavoidable harms.** Every at-risk discharge before 09:00 or after 17:00 counts as harm, though no social worker exists.
  - **Medicaid framing.** "Medicines they may not afford" is applied to Medicaid, which covers prescriptions with nominal copays. Access to follow-up is the real Medicaid problem.
  - This is a teaching-coherence issue, not a legal error.
- **Fix:**
  - Exclude social-work minutes from the audit, or measure door-to-exam instead (that is the EMTALA-relevant disparity).
  - Off-hours, accept a "discharge packet" (a clinic referral) as safe.
  - Reword the Medicaid harm to "no clinic to follow up".
- **Effort:** S.

### R6.16-15 · Low · Intentional overdose without a required acetaminophen level
- **Where:** src/engine.js:5547 (`bbod.need.n: ['bmp', 'gluc']`, `apaplev` and `sal` only under `ok`). Compare `apapod`, which requires `sal`.
- **What is wrong:** In any intentional ingestion, an acetaminophen level (and usually salicylate) is standard to exclude a silent co-ingestant (AACT, Goldfrank's). The game requires the co-ingestant level in one overdose case and not in the next. A pregnancy test for women 12–55 after an intentional overdose is also standard, and `bbod` isn't in `HCG_CASES`.
- **Fix:** Require `apaplev` in `bbod` (and `tcaod`). Add `bbod` to `HCG_CASES`.
- **Effort:** S. Check rules10 and golden.

### R6.16-16 · Low · The hydrocortisone order is fixed at "100 mg IV", which is the wrong dose for thyroid storm
- **Where:** src/engine.js:5450 (`hydrocort: { n: 'Hydrocortisone 100 mg IV' }`). It is used in `storm` (and shows as "missing: Medications (hydrocortisone 100 mg iv)").
- **What is wrong:** 100 mg IV is right for adrenal crisis. In thyroid storm, ATA 2016 gives 300 mg IV as a load, then 100 mg every 8 hours. A dose in the drug name teaches it.
- **Fix:** Name it "Hydrocortisone IV" and put the doses in each case's `why` (adrenal: 100 mg; storm: 300 mg load).
- **Effort:** S.

### R6.16-17 · Nitpick · The magnesium blurb doesn't mention eclampsia, and no dose is taught
- **Where:** src/engine.js:465 (`mag: 'Severe asthma; torsades'`). The eclampsia `why` and pitfall give no dose.
- **Fix:** Blurb: "Severe asthma; torsades; eclampsia". Pitfall: "4 to 6 g IV over 15–20 min, then 1 to 2 g an hour; calcium gluconate reverses toxicity" (ACOG PB 222).

### R6.16-18 · Nitpick · The hypothermia ECG has no Osborn (J) waves
- **Where:** src/engine.js:5522 (`'Sinus bradycardia, rate 42'`).
- **What is wrong:** At 30 °C, J waves are the classic, teachable finding (along with a long QT and shivering artefact that is absent once shivering stops). The tracing is drawn as plain sinus bradycardia.
- **Fix:** Add an "Osborn waves" pattern to `ecgSpec` (a positive deflection at the J point, largest in V3–V6) and the reading "Sinus bradycardia 42, J (Osborn) waves, long QT".

### R6.16-19 · Nitpick · Eclampsia details
- No oral nifedipine (immediate release). It is first-line with labetalol and hydralazine in ACOG PB 222. `nicard` is accepted instead (second-line).
- `hcg` is in the "fine" list for a woman 34 weeks pregnant.
- There is no fetal monitoring or left-lateral positioning anywhere in the case text.
- "Labs check for HELLP": the H (hemolysis: LDH, a smear) isn't among the tests.

### R6.16-20 · Nitpick · Tension pneumothorax pitfall: the needle sites lack the age context
- **Where:** src/engine.js:5475.
- **What is wrong:** ATLS 10th gives the 4th or 5th intercostal space just anterior to the midaxillary line for adults, and the 2nd intercostal space at the midclavicular line for children. Written as "or", it reads as interchangeable.
- **Fix:** "(adults: the 4th or 5th space in the side of the chest; children: the 2nd space at mid-collarbone)".

### R6.16-21 · Nitpick · Heat stroke: no rectal temperature
- **What is wrong:** The hypothermia case teaches a core probe. Heat stroke doesn't, though an oral or temporal reading is the most common reason exertional heat stroke is missed (ACSM 2023). Add "a rectal temperature" to the `why`.

### R6.16-22 · Nitpick · Adrenal crisis: no ECG with K 5.8
- `adrenal.wk` has no `ecg`, though the potassium is 5.8. This becomes moot if R6.16-03 option (a) lowers the K.

### R6.16-23 · Nitpick · EMTALA wording
- **Where:** src/engine.js:4479–4487 and src/ui.js:1568.
- **What is wrong:**
  - The card says "Registration says … has no insurance" before the exam, while the game states that nothing before the exam reveals the payer. Asking about insurance at registration is lawful if it doesn't delay the exam (42 CFR 489.24(d)(4)(iv)), so the card is legally fine but inconsistent with the game's own rule.
  - "Screen and stabilize everyone who comes in": stabilization is owed only when the screening exam finds an emergency medical condition. The duty applies to people who present to the dedicated ED and ask for an exam.
- **Fix:** Add "if the exam finds an emergency" to the Words entry. Change the card to "Registration flags that the patient says they have no insurance".

### R6.16-24 · Nitpick · Acute chest syndrome details
- There is no reticulocyte count (needed to separate a falling Hgb from aplastic crisis or sequestration). No extended phenotype-matched blood (C, E, K) is mentioned. The NHLBI target of pain medicine within 60 minutes of arrival isn't taught.

## Checked and correct

- **Tension pneumothorax:**
  - No test is required, and the exam decides.
  - The trachea deviates away from the affected side; hypoxia, shock and full neck veins are present.
  - Needle, then chest tube.
  - The needle is a harm in a simple `ptx`, confirmed in a.js.
- **Epidural hematoma:**
  - The lucid interval and Cushing vitals.
  - The blown pupil is on the same side as the bleed, with midline shift away from it.
  - The CT and the OR; hypertonic saline or mannitol (either fills it); levetiracetam fine.
  - TNK, heparin, enoxaparin and aspirin are harms, with reasons that don't name the bleed.
  - Lowering the pressure gets the `HARM.bp` path, which is right for Cushing.
- **Thyroid storm:**
  - Propranolol, PTU or methimazole, and a steroid (hydrocortisone or dexamethasone) are all required.
  - Aspirin is a harm (it displaces T4 from TBG).
  - "Thionamide before iodine" is right.
  - Acetaminophen is fine, and a pregnancy test is required.
- **Adrenal crisis:** hydrocortisone 100 mg IV is the fill, dexamethasone is an add-on, and "don't wait for a cortisol" is right. The potassium and dextrose problems are R6.16-03 and -04.
- **Heat stroke:**
  - Cold-water immersion to about 102 °F (38.6–39 °C), within 30 minutes.
  - CK and creatinine are required.
  - Hyponatremia is among the wrong answers (exercise-associated hyponatremia at a marathon).
  - NSAIDs are a harm.
- **Hypothermia:**
  - 86 °F is 30 °C, moderate (Swiss stage II), and shivering has stopped.
  - Active external rewarming plus warmed fluids.
  - Gentle handling (VF risk), and "not dead until warm and dead".
- **Eclampsia:**
  - Magnesium is required, and a benzodiazepine alone leaves it missing.
  - Labetalol or hydralazine (or nicardipine) for ≥ 160/110 within the hour.
  - HELLP labs, and OB delivers after stabilization.
  - The postpartum window (up to 6 weeks) is accurate.
- **Beta-blocker overdose:**
  - More beta blocker, labetalol or diltiazem is a harm.
  - Atropine, calcium, HIE and charcoal are acceptable.
  - A pressor is required at SBP 72.
- **Acute chest syndrome:**
  - Ceftriaxone plus azithromycin (NHLBI).
  - Simple transfusion for Hgb more than 1 g/dL below baseline (6.4 vs 8.5).
  - Oxygen, opioid analgesia and incentive spirometry, and admit.
- **Vitals:** every new case's door vitals and drift are physiologic (b.js). `vitalsOf` clamps 80–105.5 °F.
- **The owner's Nov 30 calls**, implemented as written:
  - Atropine is `contra` in `chb`, with a correct infranodal reason, and `RXOK.chb.pace = []` (pacing fills it).
  - `copd` goes to the ICU.
  - `gluc` is required in `od`, `stroke` and `strokew`.
  - `cta` is required on a stroke alert and optional for a walk-in.
  - `RXREQ.appy` is pip-tazo, or ceftriaxone plus metronidazole.
  - `REQ_AGE.flu` adds oseltamivir over 64.
  - Note: the AHA-ASA 2019 guideline also wants CTA for any thrombectomy candidate, walk-ins included. That is the owner's call, so it is not a finding.
- **Round 15 follow-ups:**
  - R6.15-01: an EMS pericarditis alert and a STEMI alert now carry the same consult state and the same `d2b90` goal; `cathDown` stands both down.
  - R6.15-02: pericarditis is drawn with `ST.a 0.24` and `PR 0.1`.
  - R6.15-03: `addContraIf('stemiinf', { ntg: () => true })`, with a V4R reason.
  - R6.15-04: pericarditis now accepts aspirin in the anti-inflammatory group and requires an echo.
- **EMTALA (v0.51):**
  - A screening exam and stabilization regardless of payment.
  - No deposit before the exam, and no transfer for payment before screening.
  - Payer hidden until `ev === 'done'`; the EMTALA card rotates its answers.
  - Penalties are described as fines and a lawsuit (civil monetary penalties, and private action against the hospital).
  - It is substantively correct.
- **Arrest cards touched in range:** `syncPea` (PEA is not shockable) and `atropineArr` are correct.
- **Notice:** "No licensed clinician has reviewed it yet" is still on the order sheet, the help sheets and the class-code screens.

## Summary of counts

| Severity | Count | Ids |
|---|---|---|
| Critical | 0 | |
| High | 1 | R6.16-01 |
| Medium | 4 | R6.16-02, 03, 04, 05 |
| Low | 11 | R6.16-06 to 16 |
| Nitpick | 8 | R6.16-17 to 24 |
