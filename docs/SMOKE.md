# Smoke checklist

Run this by hand on a real phone before each merge into `main`, after `npm test`, `npm run stress` and the Chrome UI tests pass. Serve the folder (`python3 -m http.server 8000`) and open it from the phone over the local network, or use the deployed preview. Tick each line. Anything that fails blocks the merge.

## Start
- [ ] First visit (clear site data): the About page shows; **Start** is reachable without zooming.
- [ ] The main menu shows both roles; switching role changes the subtitle.
- [ ] Play a shift lists Five-Minute Rush, Quiet Tuesday, Manic Monday, Full Moon Friday, scenarios and weather.

## Charge nurse (Manic Monday)
- [ ] The first-shift card shows and **Start the shift** starts the clock.
- [ ] Register and triage a walk-in; place a patient in a clean room.
- [ ] Assign a provider; send EVS to a dirty room with one tap.
- [ ] **Next** jumps to the most urgent task.
- [ ] Open the Team sheet and the divert status; close both.
- [ ] Pause, then resume; the clock stops and starts.
- [ ] Switch to the list board and back to the floor plan.

## Attending (Manic Monday)
- [ ] Open your patient; sign orders from at least two menus.
- [ ] Results come back; pick a diagnosis; make the disposition call.
- [ ] A patient of yours in cardiac arrest shows **Run the code** with a countdown; each rhythm check is a card with a result card after it, and the code resolves.
- [ ] Answer a radio call; the result card explains the answer.

## End and resume
- [ ] Leave mid-shift through the menu; **Resume your shift** brings it back at the same time.
- [ ] Sideways on the flat floor plan (3D floor off): a tap between two staff at the nurses' station opens **Which one?**; a tap on a room opens the room; the waiting meter sits in the left rail above Next; every label on the floor is readable.
- [ ] On the list board, scroll to the end: the meter (left) and Next (right) share one row and cover neither the last room nor the radio log.
- [ ] As the attending, call one diagnosis wrong and sign one ECG wrong, then end the shift: the summary shows why for each, and the ECG's tracing.
- [ ] Finish a Five-Minute Rush; the end-of-shift report shows scores, stars and the M&M lines. As charge nurse it shows the pace line (door to provider); the menu shows the career rank and the report says what the shift added.
- [ ] Attending: the report's four scores are your own (Clinical, Diagnoses, Radio, Legal). During the shift a diagnosis card keeps your call with no right or wrong, and a wrong consultant doesn't name the right one.
- [ ] With a shift saved, start a different one: it asks before replacing the saved shift; "Keep my shift" goes back.
- [ ] In a shift, the phone's back button closes an open card, or opens the pause menu.
- [ ] Sideways: the top strip buttons are easy to tap (about 44 px). On the flat floor plan, labels read at 12 px or more and a tap near a small target still reaches it.
- [ ] Sideways on the list board: the top block scrolls away with the rooms, and Menu stays in the corner.
- [ ] Attending, Manic Monday: a message says the charge nurse put a patient on your list; the card has See this patient and Next says "On your list: see them". Leave one: after 45 minutes it looks worse, and after an hour it goes to another doctor.
- [ ] Attending, any shift: an ECG card says Requires Physician Signature and shows a 12-lead with no reading; STEMI / No STEMI (and Repeat ECG on Arrival for an ambulance ECG) sign it; tapping the tracing opens it full screen and it can be read sideways.
- [ ] Attending report: "Patients you saw: N" with what each star needs (30, 24, 18; Rush 5, 4, 3).

## Class code
- [ ] Make a code; it scrolls into view with no sideways scrolling, says "Class results are on", and the **instructor key is hidden**. Show key shows it; Copy key says Copied only if it worked. Tap another shift: it asks before replacing the code on screen.
- [ ] Enter the code on a second device; both get the same first patients.
- [ ] A mistyped code is refused before Start.
- [ ] On the second device, finish the shift (a Five-Minute Rush is quickest). The Send box shows the score being sent; an email address or a full name in the box is refused; Send with initials ("S.K.") says it went. Leaving the summary before sending asks first.
- [ ] On the first device, Class results lists the code; Results shows the result. Download CSV saves a file. Delete it (it asks first; a quick double tap doesn't delete).
- [ ] Forget the key on that device; the code leaves the list. "A code made on another device": the key shows as dots while typed (Show reveals it); type the code and the key, then press **Go** on the phone keyboard: the results show at once. Close the sheet and open Class code again: nothing typed is left in the boxes.
- [ ] On a third device or a private window with no key, Class results shows no names, only "Open with an instructor key".

## Learn
- [ ] Orientation chapter 1 runs to the end.
- [ ] One guided lesson and one case-card lesson run to the end.
- [ ] The Words glossary opens and searches.

## Platform
- [ ] 3D floor on: it draws and rooms can be tapped. 3D off: the flat map shows.
- [ ] Turn the phone sideways and back; the layout follows.
- [ ] Airplane mode, then reload: the game still opens (offline).
- [ ] Reduced motion on (phone setting): figures stop walking, nothing blinks.
- [ ] Attending: open an ECG full screen on a phone. It starts at lead I. Sign it with a mouse on a laptop: one click takes.
- [ ] ECG lesson, sideways: the card stays on screen and scrolls; tapping a practice tracing opens it full size.
- [ ] Attending: the full-screen ECG stops the clock; Escape (or Back) closes it and the patient card stays.
- [ ] End of an attending shift with an ECG signed wrong: its tracing on the summary opens full screen with the reading.
- [ ] Lessons > ECG on an upright phone: no "Turn your phone sideways" card.
- [ ] 3D floor (served, not file://): it opens top-down; Settings > 3D view switches to angled and back; taps on a room work in both.
- [ ] Numbers, timers, buttons and chips are in the bold game font (Rubik); titles and card text stay in Cardo; nothing wraps or overflows on an upright phone; cards and sheets slide in.
- [ ] One mode (v0.42): the main menu has no role picker; a shift starts with "Night shift hands you the whole ED"; you room patients and assign providers yourself, and nothing does it for you.
- [ ] Tap a new patient, then **Direct their care** (top of the card); give them a provider; after the exam the order sheet is yours; name the diagnosis; make the call.
- [ ] The Box: Find a doctor, then the medic's call opens for you to answer. An alert report: Take report.
- [ ] The summary shows seven scores (Patients, Flow, Staff, Clinical, Diagnoses, Radio, Legal) and "Patients whose care you directed"; the menu shows one rank.
- [ ] Learn: Orientation offers "1. The board" and "2. The patients", and both play through.
- [ ] Stylized rooms (v0.43, served so the 3D floor loads): from above, each room has a dark outline, a warm floor, a white bed with a teal blanket; resus bays have red tape; no long shadows cross the rooms; the angled view still works.
- [ ] Stylized people (v0.44, 3D floor, zoom in): staff show bold, flat scrub colours and bigger heads; from straight above each badge sits just below its person; tapping a person or their badge still selects them.
- [ ] Motion and sound (v0.45, Sound on): a soft hum under the shift that stops on Pause; a door chime for a walk-in and a rising siren for an ambulance; a small bell on a discharge; a sparkle when EVS finishes a room; buttons press in; a score that changes flashes; 3D badges pop in. With the phone's Reduce Motion on, nothing pops or flashes.
- [ ] A computer (v0.46, a laptop or desktop browser): Space pauses and resumes; 1 to 4 change the speed; the arrows and WASD move the floor; + − 0 zoom; T, B, H open the team, the Box, How to play (with a Keyboard list); on a big monitor the floor's badges and signs are readable.
- [ ] Insurance (v0.51): in a week shift, a patient's card says insurance shows after the screening exam; after the exam it shows the payer and Social work; the summary is a six-sided shape with Payer, the EMTALA card's three answers read clearly.
- [ ] Depth, credentials, first shift (v0.52): a fresh device shows Try a five-minute shift and its recap once; Settings cycles Depth with a tip; a Story shift says it earns no rank; Credentials lists seven ranks and fits the phone.
- [ ] Cards (v0.50): after Monday the summary offers three cards and No card, each with a green upside and a red cost, readable without zoom; Next shift appears only after a pick; Wednesday starts with "Your cards".
- [ ] Run a week (v0.49): Run a week, Start today's week; Monday's clock moves visibly faster; at the end the summary shows the week with Next shift: Wednesday; Give up this week needs two taps.
- [ ] Score shape (v0.48): finish a Five-Minute Rush; the summary shows a five-sided shape with every label and value readable, five cards below it, and no sideways scroll; a second, better Rush shows the first one dashed.
- [ ] Google sign-in (v0.47, after the setup is done): edcodeblack.com opens on Sign in with Google; a tester account gets in; an account not on the list is told so and can switch accounts; the owner's account sets up the authenticator from the QR code once, then asks for a 6-digit code on a new sign-in; airplane mode on a device that got in before still plays.
