# Smoke checklist

Run this by hand on a real phone before each merge into `main`, after `npm test`, `npm run stress` and the Chrome UI tests pass. Serve the folder (`python3 -m http.server 8000`) and open it from the phone over the local network, or use the deployed preview. Tick each line. Anything that fails blocks the merge.

## Start
- [ ] First visit (clear site data): the About page shows; **Start** is reachable without zooming.
- [ ] The main menu has no role picker (one mode since v0.42).
- [ ] Play a shift lists Five-Minute Rush, Quiet Tuesday, Manic Monday, Full Moon Friday, scenarios and weather.

## A shift (Manic Monday)
- [ ] The first-shift card shows and **Start the shift** starts the clock.
- [ ] Register and triage a walk-in; place a patient in a clean room; a hallway bed tapped while placing is green and takes them.
- [ ] Assign a provider; send EVS to a dirty room with one tap.
- [ ] **Next** jumps to the most urgent task.
- [ ] Open the Team sheet and the divert status; close both.
- [ ] Pause, then resume; the clock stops and starts.
- [ ] Switch to the list board and back to the floor plan.
- [ ] Direct a patient's care before the exam; after the exam, sign orders from at least two menus.
- [ ] Results come back; pick a diagnosis; make the disposition call.
- [ ] A directed patient in cardiac arrest shows **Run the code** with a countdown; each rhythm check is a card with a result card after it, and the code resolves.
- [ ] Answer a radio call through a doctor on the line; the result card explains the answer.

## End and resume
- [ ] Leave mid-shift through the menu; **Resume your shift** brings it back at the same time.
- [ ] Sideways on the 3D floor: a tap on a room opens the room; a tap on a person selects them; the waiting meter sits in the left rail above Next; every label on the floor is readable.
- [ ] On the list board, scroll to the end: the meter (left) and Next (right) share one row and cover neither the last room nor the radio log.
- [ ] Call one diagnosis wrong and sign one ECG wrong, then end the shift: the summary shows why for each, and the ECG's tracing.
- [ ] Finish a Five-Minute Rush; the end-of-shift report shows the shape, stars and the M&M lines; the menu shows the career rank and the report says what the shift added.
- [ ] During the shift a diagnosis card keeps your call with no right or wrong, and a wrong consultant doesn't name the right one.
- [ ] With a shift saved, start a different one: it asks before replacing the saved shift; "Keep my shift" goes back.
- [ ] In a shift, the phone's back button closes an open card, or opens the pause menu.
- [ ] Sideways: the top strip buttons are easy to tap (about 44 px). On the 3D floor, labels are readable and a tap near a person still reaches them.
- [ ] Sideways on the list board: the top block scrolls away with the rooms, and Menu stays in the corner.
- [ ] Any shift: an ECG card says Requires Physician Signature and shows a 12-lead with no reading; STEMI / No STEMI (and Repeat ECG on Arrival for an ambulance ECG) sign it; tapping the tracing opens it full screen and it can be read sideways.
- [ ] The report: "Patients whose care you directed: N" with what each star needs (Rush 3, 2, 1; Quiet Tuesday 14, 11, 8; Manic Monday 11, 8, 6; Full Moon Friday 8, 6, 4).

## Class code
- [ ] Make a code; it scrolls into view with no sideways scrolling, says "Class results are on", and the **instructor key is hidden**. Show key shows it; Copy key says Copied only if it worked. Tap another shift: it asks before replacing the code on screen.
- [ ] Enter the code on a second device; both get the same first patients.
- [ ] A mistyped code is refused before Start.
- [ ] On the second device, finish the shift (a Five-Minute Rush is quickest). The Send box shows the score being sent; an email address or a full name in the box is refused; Send with initials ("S.K.") says it went. Leaving the summary before sending asks first.
- [ ] On the first device, Class results lists the code; Results shows the result. Download CSV saves a file. Delete it (it asks first; a quick double tap doesn't delete).
- [ ] Forget the key on that device; the code leaves the list. "A code made on another device": the key shows as dots while typed (Show reveals it); type the code and the key, then press **Go** on the phone keyboard: the results show at once. Close the sheet and open Class code again: nothing typed is left in the boxes.
- [ ] On a third device or a private window with no key, Class results shows no names, only "Open with an instructor key".

## Learn
- [ ] Orientation chapter 1 runs to the end; part 2's chapter 4, Your real shift, runs to the end.
- [ ] One guided lesson and one case-card lesson run to the end.
- [ ] The Words glossary opens and searches.

## Platform
- [ ] The 3D floor draws and rooms can be tapped; zoomed all the way out every room shows its number, readable without zoom. Settings has no Floor switch. Opened from a file (file://), the board is the list, with a message.
- [ ] Turn the phone sideways and back; the layout follows.
- [ ] Airplane mode, then reload: the game still opens (offline).
- [ ] Reduced motion on (phone setting): figures stop walking, nothing blinks.
- [ ] Open an ECG full screen on a phone. It starts at lead I. Sign it with a mouse on a laptop: one click takes.
- [ ] ECG lesson, sideways: the card stays on screen and scrolls; tapping a practice tracing opens it full size.
- [ ] The full-screen ECG stops the clock; Escape (or Back) closes it and the patient card stays.
- [ ] End of a shift with an ECG signed wrong: its tracing on the summary opens full screen with the reading.
- [ ] Lessons > ECG on an upright phone: no "Turn your phone sideways" card.
- [ ] 3D floor (served, not file://): it opens top-down; Settings > 3D view switches to angled and back; taps on a room work in both.
- [ ] Numbers, timers, buttons and chips are in the bold game font (Rubik); titles and card text stay in Cardo; nothing wraps or overflows on an upright phone; cards and sheets slide in.
- [ ] One mode (v0.42): the main menu has no role picker; a shift starts with "Night shift hands you the whole ED"; you room patients and assign providers yourself, and nothing does it for you.
- [ ] Tap a new patient, then **Direct their care** (top of the card); give them a provider; after the exam the order sheet is yours; name the diagnosis; make the call.
- [ ] The Box: Find a doctor, then the medic's call opens for you to answer. An alert report: Take report.
- [ ] The summary shows the five-sided shape (Patients, Clinical, Flow, Staff, Legal; Payer too on a week shift) and "Patients whose care you directed"; the menu shows one rank.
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
- [ ] Google sign-in (v0.47, after the setup in supabase/README.md is done): edcodeblack.com opens on Sign in with Google, with "Signing in shares your Google email, name and picture. Details" above it; a tester account gets in; an account not on the list is told so and can switch accounts; the owner's account sets up the authenticator from the QR code once, then asks for a 6-digit code on a new sign-in; airplane mode on a device that got in before still plays.
- [ ] Round 16 (v0.55): a week shift starts at ½× and the speed button cycles ½×, 1×, 2×, 3×, 4×; the top strip has a Payer pill on week shifts only; on a laptop, Tab to a room rings it on the 3D floor.
