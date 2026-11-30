# Clinical pre-review (v0.37.0 → v0.38.0)

Three hostile emergency-physician agents read every packet against current guidelines before the owner's review: part A (cardiac,
respiratory, arrest cards, ECGs), part B (the other core cases), part C (neuro, endocrine, infections, OB/GYN, GU, GI, tox, radio).
Totals: **0 Critical, 13 High, 41 Medium, 41 Low, 14 Nitpick (109)**. This file lists what was done with each Critical, High and Medium,
and what is left for the owner. The owner's review is the sign-off; this pass only removes errors first.

## High (13): all fixed in v0.38.0

| ID | Condition | Fix |
|---|---|---|
| CR-A-01 | Arrest cards (trauma, limb) | Synchronized cardioversion on a PEA card now says "PEA is not shockable" (new `syncPea` reason) instead of telling the learner to defibrillate |
| CR-A-02 | Pericarditis | No fever (99.5 °F): a fever over 38 °C is a high-risk sign that means admission, and the key is home |
| CR-A-03 | Aortic dissection | Pitfall no longer says "never give blood thinners for chest pain": rule out dissection first *when the story fits the aorta* |
| CR-B-01 | Subdural on warfarin | Hypertonic saline and mannitol are fine add-ons; the why text says so for a blown pupil |
| CR-B-02 | Subdural on warfarin | CT of the neck is required (over 65, fall down stairs, GCS 12) |
| CR-B-03 | Open femur | FAST, chest X-ray and pelvis X-ray are required (negative FAST result added); why text adds splint and pulse recheck |
| CR-B-04 | Cellulitis | Oral cephalexin no longer fills the IV antibiotic slot; IV clindamycin does |
| CR-B-05 | UTI | Trimethoprim-sulfamethoxazole fills the slot |
| CR-B-06 | Migraine | Dexamethasone is a fine add-on (and diphenhydramine moved from the slot to add-ons, CR-B-24) |
| CR-B-07 | Behavioral health | No routine labs required (ACEP); the exam now states a plan to overdose, so admission is justified (CR-B-08) |
| CR-C-01 | Radio packet | The packet now prints the right multiple-choice answer (it said "Deny" for 10 calls) |
| CR-C-02 | SAH | The optional CT angiogram shows the aneurysm |
| CR-C-03 | Ruptured ectopic | The optional pelvic ultrasound shows an empty uterus, an adnexal mass and blood |

## Medium: fixed

A-04 (arrest cause cards in the packet), A-05 (ECG picture caught a crash card; the renderer now draws over the game), A-07 (fluids an
add-on in inferior STEMI), A-08 (heart lesson orders heparin too), A-09 (A-fib cardioversion window: under 12 hours with low stroke
risk), A-10 (COPD door vitals), A-12 (oxygen in severe asthma), A-13 (troponin required in heart failure), A-14 (no routine labs for a
clear faint), A-15 (pneumonia BMP shows BUN), A-16 (septic shock blood gas), A-17 (massive PE BNP, lactate, duplex), A-18 (AAA lactate),
A-19 (tension pneumothorax wording), A-20 (NSTEMI ST depression deeper). B-08, B-10 (overdose lesson ESI 1, naloxone kit), B-11 (alcohol:
fluids optional, thiamine fine, glucoses agree), B-12 (GI bleed: acid blocker, blood early), B-13 (trauma lactate; pelvis X-ray
required, lesson updated), B-14 (open femur splint and pulse), B-15 (subdural with herniation goes to the OR), B-18 (aspirin is a harm
in a clot-buster candidate), B-21 (no heparin drip for a DVT going home), B-22 (sepsis choices and cefepime), B-23 (lidocaine for a
laceration repair), B-24. C-04 to C-10 (hypoglycemia and nec fasc results, harm reasons, ondansetron never wrong in TCA, mesenteric
ischemia antibiotics, hyperkalemia dialysis wording, radio nitro wording).

## Medium: not fixed (for the owner, or the next pass)

- **CR-A-06 Complete heart block:** atropine alone still fills the pacing slot. Requiring pacing needs a change to how the answer key
  fills a procedure slot; tried and reverted.
- **CR-A-11 COPD on BiPAP, drowsy:** admitted to a hospitalist bed; step-down or ICU is more usual. A disposition decision.
- **CR-B-09 Opioid overdose** and **CR-B-16 Stroke:** the fingerstick glucose should be the required sugar test (not the tox screen or
  the BMP). Both lessons are built around the current orders; this needs the lessons rewritten together.
- **CR-B-17 Stroke (EMS alert):** a CT angiogram should be required for a likely large-vessel stroke.
- **CR-B-19 Appendicitis:** antibiotics should be required and need both gram-negative and anaerobic cover; the answer-key format
  can't yet say "pip-tazo, or ceftriaxone plus metronidazole".
- **CR-B-20 Flu:** oseltamivir should be required at 65 or older; the age rule needs a required drug group to add to.
- **CR-C-23 MIEMSS pack:** the 2026 protocol section numbers, thresholds and "New in 2026" claims need checking against the 2026 book.

## Low and Nitpick

Fixed: A-23, A-32, A-37, A-39, B-26 (wording), B-27, B-29, B-31, B-33, B-37, B-41, C-11 to C-14, C-16, C-17, C-20 to C-22, C-24 to C-27.
The rest are in the three reports (part A, B and C hand-backs, Nov 30, 2026) and wait for the owner's review.

## The owner's decisions (Nov 30, 2026): done in v0.39.0

CR-A-06 (no atropine in CHB; pacing), CR-A-11 (COPD on BiPAP, drowsy: ICU), CR-B-09 and CR-B-16 (fingerstick required in overdose and
stroke, lessons rewritten), CR-B-17 (CT angiogram for an EMS stroke alert), CR-B-19 (appendicitis antibiotics with gut-bacteria cover),
CR-B-20 (oseltamivir at 65 or older), CR-C-23 (the MIEMSS pack is correct as written). No Medium is left open.
