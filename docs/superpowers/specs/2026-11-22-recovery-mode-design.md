# Recovery mode — design

Status: **draft for the owner's approval** (written 2026-11-21 night). No recovery code is written until it's approved.
Research behind it (sources, quotes, what couldn't be verified): `docs/superpowers/specs/2026-11-22-recovery-research.md`.

## 1. Why

The owner is having a lumbar microdiscectomy next week. After it there is no gym for weeks or months, and Rafeqi must
keep giving a training and nutrition plan that fits each stage of recovery. The same has to work for **any user with a
severe injury or surgery**, including people who haven't seen a doctor yet but are in real pain.

Success: on the day after surgery the app shows a walking + gentle-exercise plan that respects the surgeon's limits,
nutrition that supports healing (no diet), a warning-sign check that sends the person to a doctor when it matters, and
a path back to normal training only when the surgeon or physio clears each step.

## 2. Goals, non-goals, anti-goals

Goals
- Two paths, decided by the owner:
  - **Path A — clinician-led (main).** The user enters the surgery or injury, its date, and the limits their surgeon or
    physio gave. The plan stays inside those limits. A stage moves forward **only** when the user ticks "my surgeon /
    physio cleared me for the next stage".
  - **Path B — no doctor yet.** Time-based stages that are more conservative than path A, and each move forward also
    needs pain logs that are stable or falling and no warning signs. A "please see a doctor" banner is always shown.
    Severe pain without a doctor can't go past the gentle stages (R0–R1) until the user ticks "I've seen a doctor"
    (then it may reach R3; only a real clearance unlocks R4).
- Microdiscectomy gets a detailed protocol. Every other severe injury or surgery gets a **generic protocol** built on
  the existing injury rules (body area, painful movements, restrictions).
- The plan can be set up **before** the surgery date: until that date the normal plan runs (with the back restrictions
  already entered); on the day it switches to recovery automatically.
- Warning signs are split by urgency: **emergency** (stop everything, "call 123 / go to the nearest hospital, don't
  drive yourself"), **urgent** ("contact your surgeon or doctor today"), and the existing **pause this area**.
- Nutrition during recovery: no calorie deficit or surplus while healing, protein kept up, fibre and water emphasised
  (painkillers often constipate).

Non-goals (left to the clinician, never in the app)
- Diagnosing anything; medicines (painkillers, blood thinners, antibiotics); wound care; deciding that a stage may start;
  driving and return-to-work decisions; brace or sling use.
- Detailed protocols for other operations (fusion, ACL, rotator cuff, fractures) — later; they use the generic one now,
  and **spinal fusion, multi-level or revision surgery, a known spinal-fluid leak, infection or nerve weakness before
  surgery** make the app refuse automatic stage timing: path A only, every stage by clearance.

Anti-goals (a failure even if it "works")
- The app pushes someone into a harder stage on time alone when they had surgery.
- A typical timing ("most leaflets say about 6 weeks") reads like a medical instruction.
- The LLM decides or changes a stage, a limit, or a warning message. (CLAUDE.md rules 5–6: the engine decides; the AI
  may later only write explanation text; red-flag messages are always fixed templates.)
- Any free-form input to the AI (no chat). The clinician's limits are entered as a fixed form, not free text.

## 3. Constraints (from CLAUDE.md and the existing app)

- Every number from tested engine code, with a reason (EN + AR) carrying its rule and source; rules in
  `data/rules/recovery.yaml` with `summary`, `uses`, `source`, `ref`.
- New tables have `user_id`, every query filters by it, and `tests/backend/test_isolation.py` covers them.
- The look stays the designed one: new screens are built only from existing components and tailwind tokens (`design/`
  has no recovery screens; nothing in `design/` is edited).
- Tests never need the books, the real DB, `.env` or an LLM.
- No prices or brands; no chat.

## 4. Approaches considered

1. **Extend the injury system (chosen by the owner).** A recovery attaches to an injury; a new rules file defines stages;
   a new engine module replaces the gym program with the stage's plan and adjusts nutrition. Reasons, "Why this plan",
   check-ins and pain logs keep working.
2. A separate "recovery plan" type with its own screens and tables — duplicates logging, check-ins and "Why this plan".
3. Only existing features (severity 5 + paused areas) — can't express "no gym", "walking only" or "max 5 kg".

## 5. Design

### 5.1 Data (one Alembic migration)

- `recoveries` (user_id, injury_id → injuries, `protocol` (`lumbar_microdiscectomy` | `generic`), `path` (`A` | `B`),
  `kind` (`surgery` | `injury`), `start_date` (surgery date, or the day path B starts), `stage` (R0–R4),
  `stage_since`, `limits` (JSON, the fixed form below), `seen_doctor` (bool, path B), `exclusions` (fusion,
  multi-level, revision, csf_leak, infection, prior_weakness → forces clearance-only), `status` (`planned` |
  `active` | `finished`), timestamps). One active recovery per injury.
- `recovery_stage_changes` (user_id, recovery_id, from_stage, to_stage, `why` (`clearance` | `path_b_gate` |
  `regressed_warning` | `user_set`), `cleared_by` (`surgeon` | `physio` | `doctor` | null), `at`). The history shows on
  the recovery card and "Why this plan".
- `symptom_checks` (user_id, recovery_id, date, source `session` | `checkin`, `answers` JSON {question id: yes/no},
  `result` `ok` | `urgent` | `emergency`, `resolved_at`). The questions live in `data/rules/recovery.yaml`, each with its
  urgency and the protocols / body areas it applies to:
  - every recovery: fever or a red / hot / leaking / opening wound (urgent); one calf swollen, red or painful (urgent);
    chest pain or breathlessness (emergency); constant pain that keeps getting worse (urgent); new numbness or weakness
    in the injured limb (urgent).
  - spine (lumbar protocol, or a generic recovery of the back): numbness around the genitals, bottom or inner thighs
    (emergency); trouble peeing, or not feeling or controlling pee or poo (emergency); symptoms in both legs
    (emergency); new leg or foot weakness, tripping (urgent); severe headache that's worse sitting up (urgent).
- Lifecycle of a result: **emergency** locks the whole plan (no sessions, a full-screen message with 123 and "ask
  someone to take you; don't drive yourself") until the user ticks "a doctor has seen me since"; **urgent** holds the
  plan (walking only) until the user ticks "I contacted my surgeon / doctor". After either, path A **holds** the stage
  (the surgeon decides whether to go back) and path B goes **back one stage**. Starting a recovery session needs the
  check (one tap "none of these" when all are no); it can't be skipped. The existing "pause this area" flags stay as
  they are.
- Clinician limits form (`limits` JSON, every field optional; defaults come from the protocol, marked "typical"):
  `max_lift_kg`, `no_bending_until`, `no_twisting_until`, `max_sitting_min`, `no_driving_until`, `no_swimming_until`
  (wound), `walking_min_per_day` (if given), `physio_exercises_given` (bool: "my physio gave me my own exercises" →
  the app shows its gentle list as optional and says "do your physio's exercises first").

### 5.2 Rules: `data/rules/recovery.yaml`

- `kind: safety`, labelled **"Rafeqi safety rule"** on "Why this plan" (same label as the owner's N5 decision), with
  `ref` pointing to the public guidance (organisation, leaflet title, URL, date, 1–2 sentence paraphrase). The rule
  loader is extended so a safety rule's `ref` may be a guideline instead of a book. Numbers no source gives stay
  `placeholder: true` ("Not yet from a source").
- **Stages for `lumbar_microdiscectomy`** (typical timings from UK NHS leaflets; path A advances only on clearance, so
  the timing is shown only as "typical — ask your surgeon"):

  | Stage | Typical (A) | Path B minimum | Plan | Not allowed |
  |---|---|---|---|---|
  | R0 Protect | days 0–14 | 14 days | daily walks little and often, building each day; bed exercises (ankle pumps, glute squeezes, quad sets, seated knee straightening, deep-tummy-muscle activation); log roll; sit ≤ 20 min then stand | bending, twisting, lifting > ~1 kg, gym, swimming until the wound heals, impact |
  | R1 Gentle rehab | weeks 2–6 | 6 weeks of logs | walking towards 20–30+ min a day; floor exercises (bridge, knee rolls, bent-knee fall-out, cat-camel, gentle bird-dog); exercise bike and swimming once cleared and the wound is healed; supported upper-body work at very light loads only if cleared | loaded bending or twisting, heavy lifting, sit-ups / crunches / leg raises, squat / deadlift / good-morning / bent-over row with load, back extensions, impact |
  | R2 Rebuild | weeks 6–12 | 12 weeks | core and hip strength (bracing, knee planks, side planks, bridges), stick hip-hinge practice, machine lower body in a pain-free range, supported rows, goblet squat with light load; incline walking, bike, swim; lifting cap ~10 kg | heavy barbell squat / deadlift / good morning, loaded spinal bending or twisting, impact, max efforts |
  | R3 Back to lifting | months 3–6 | 6 months + "seen a doctor" | the normal program with recovery tags still excluded at first, conservative loads (existing `conservative` + `injury_load`), small weekly steps | max efforts, heavy high-volume hinging, twisting power moves, contact sport |
  | R4 Full training | not before 3–6 months | clearance only | normal plan; running via walk/jog intervals; `conservative` stays on for 4 more weeks | whatever the surgeon still forbids |

  **Numbers vs. stages:** the clinician's *numbers* (kg, sitting minutes, walking minutes) replace the stage's typical
  numbers, in both directions (surgeon says 5 kg → 5 kg; surgeon says 10 kg in R1 → 10 kg). The stage's *movement
  exclusions* (loaded bending, twisting, impact…) are lifted only by moving to the stage that allows them, i.e. a
  clearance. A "no bending until" date passing unlocks nothing on its own; it only shows "your surgeon's date has
  passed — ask whether you're cleared for the next stage". So a higher kg limit never unlocks an excluded movement.
- **Generic protocol** (any other severe injury/surgery): the same stage names, driven by the injured body area
  (`region_joints`). R0: the injured area paused; after **surgery** no gym at all (walking unless the area is a
  leg/hip/ankle, else seated mobility and breathing); after an **injury without surgery** the rest of the body keeps
  training at `conservative` loads (a wrist fracture doesn't stop leg training). R1: gentle range of motion for the area
  (catalogue mobility moves tagged for that joint), rest of the body at light loads. R2: the area comes back with
  `recovering` loads and its restrictions. R3: normal plan, `recovering`. R4: normal. Path B minimum days are the same
  conservative numbers as the spine table (14 days, 6 weeks, 12 weeks, 6 months), all `placeholder: true` ("not yet
  from a source"), because no source gives generic timings.
- **R3 and R4 details:** in the first 4 weeks of R3 the recovery tags of the protocol stay excluded (lumbar:
  `spinalFlexionLoaded`, `axialLoad`, `spinalRotation`; generic: the area's restrictions); after 4 weeks in R3 they come
  back at `recovering` loads with a reason line. On entering R4 a 4-week timer keeps the `conservative` settings on, then
  the recovery is `finished` and the injury `resolved` (the user confirms).
- **Path B gates** (all must hold to move up one stage): minimum days in the stage; the last 3–5 pain logs stable or
  falling; no warning sign for 7 days; pain < 7; no paused area. Any warning sign: hold the stage and go **back one
  stage** (logged as `regressed_warning`).
- **New movement tags** (in `data/vocab/movements.yaml`): `spinalFlexionLoaded`, `spinalRotation`, `axialLoad`,
  `spinalExtensionLoaded`, `impact` (if `jump` isn't enough). Every exercise in the catalogue gets tagged (the anatomy
  book's lumbar cautions — squats, deadlifts, good mornings, bent-over / T-bar / seated rows, back extensions, sit-ups,
  leg raises, twists — are the reference, with page numbers). The limits map onto these tags (no bending → excludes
  `spinalFlexionLoaded`; no twisting → `spinalRotation`).
- **Lift cap**: an exercise whose planned load (bar total, or one dumbbell × 2) would exceed `max_lift_kg` is swapped for
  a lighter substitute or dropped; progression stops at the cap and says so.

### 5.3 Engine: `backend/app/engine/recovery.py`

- `recovery_plan(person, recovery, catalogue, today)` → the week: daily walking target (minutes, building by a fixed
  step a day in R0, by week after), the stage's exercise list (from new catalogue entries: ankle pumps, glute squeeze,
  quad set, seated knee extension, deep-tummy activation, log roll, bridge, knee rolls, bent-knee fall-out, cat-camel,
  bird-dog, knee plank, side plank, stick hip hinge — how-to in our own words, images where the Free Exercise DB has
  them), and from R2 the normal `build_program` with the recovery tag exclusions and the kg cap. Warm-up, cool-down and
  cardio rules apply only where the stage allows them.
- `next_stage_check(recovery, pain_logs, symptom_checks, today)` → `allowed`, `waiting_for` (clearance / days / pain /
  doctor tick), with reasons. Path A never auto-advances; path B advances when every gate holds and the user confirms.
- `classify_symptoms(check)` → ok / urgent / emergency (fixed lists from the research, section 2).
- `generate_plan` (plans.py) uses `recovery_plan` instead of the gym program when a recovery is `active`; weekly review
  never changes the stage and never increases training load beyond the stage.

### 5.4 Nutrition during recovery

- R0–R1 (and any stage while a warning sign is open): calories at **maintenance** using the lower activity level
  ("mostly sitting"), whatever the goal; the 2-weekly calorie review is paused. From R2 the user's goal returns, with
  the deficit capped by the existing `conservative` rule until R4.
- Protein: the normal target, never below 1.5 g/kg (ESPEN surgical figure from a secondary source; `placeholder: true`
  until a dietitian reviews).
- Fibre and fluids: the meal optimizer gets a fibre minimum in R0–R1 (NHS general guidance of 30 g a day for adults,
  to be checked against nhs.uk), the C7 water guide, and a fixed tip card "painkillers can cause constipation: walk,
  drink, high-fibre foods (ful, lentils, baladi bread, vegetables, fruit)". No supplements.

### 5.4b Starting, editing and ending a recovery

- A recovery is started only from the "This is serious / I'm having surgery" flow (the user's choice). Rafeqi suggests
  it — never starts it — when an injury has severity 5 or a pain log of 7+.
- Surgery → always path A (there is a surgeon). Path B is for injuries without a clinician; it always uses the generic
  protocol (a back injury gets the generic protocol with the spine questions and back tags) and starts at R0.
  "Severe" for the path B cap means: severity 5, or pain 7+ in any of the last 3 logs, or any urgent symptom.
- A `planned` recovery (surgery date ahead) can be edited (date, limits) or cancelled from Injuries. On the start date
  the next plan build switches to recovery and rebuilds the current week in place (meals kept when the nutrition
  targets don't change, as swaps do today).
- An injury with a recovery keeps its existing pause and severity behaviour; the recovery's stage rules add to them.

### 5.5 Screens (existing components only)

- **Injuries → "This is serious / I'm having surgery"**: protocol (microdiscectomy / other surgery / serious injury),
  date, "has a surgeon, doctor or physio told you what you may do?" (yes → path A + limits form; no → path B with the
  doctor banner), the exclusion questions, current stage (path A: "what did your surgeon say you may do now?" picks
  the stage).
- **Home recovery card**: stage name, today's walk target, allowed / not yet, what the next stage is waiting for, button
  "My surgeon / physio cleared me for the next stage" (path A) or "Move up" when the gates hold (path B), history.
- **Symptom check**: before each recovery session and in the weekly check-in (fixed yes/no questions — allowed by
  rule 5). Emergency → a full-screen message with 123 and "don't drive yourself"; urgent → "contact your surgeon or
  doctor today", and the plan holds until the user ticks "I contacted them".
- **Workouts week**: walks and rehab sessions shown as days like cardio days are today, marked done with minutes.
- **Why this plan**: the stage, its gates, the limits used, each excluded exercise with the limit that excluded it.
- English and Arabic for everything; the Arabic medical wording is flagged for the owner to review.

### 5.6 Tests

- Engine: every stage's plan for both protocols; limits override defaults; kg cap; tag exclusions; path A never
  auto-advances; path B gates (each gate failing on its own); regression on a warning sign; symptom classification
  (each emergency and urgent item); nutrition maintenance in R0–R1 and the protein floor; the fibre minimum.
- API + isolation for the three new tables. Migration test (models = migrations).
- Persona 6: a 30-something man, 4 days of gym, microdiscectomy on a set date, path A — before, on the day, R1, R2.
- Playwright: set up a recovery before the surgery date, see the switch on the day (fixed clock), symptom check →
  emergency screen, clearance → next stage, Arabic.

## 6. Decided by the owner

- Approach 1 (extend the injury system). Path A first, path B as the fallback when no clinician is involved.
- Build order after approval: recovery mode before the rest of the AI plan (C, D, E), because the surgery is next week.

## 7. My calls (the owner can change any of these)

- Path B cap: R1 without the "seen a doctor" tick, R3 with it, R4 only with a clearance.
- Fusion / multi-level / revision / spinal-fluid leak / infection / weakness before surgery → no automatic timing.
- Recovery rules labelled "Rafeqi safety rule" with the public guidance as the reference.
- Typical timings shown only as "typical — ask your surgeon".
- Emergency number shown: 123 (Egypt ambulance).
- Maintenance calories in R0–R1 whatever the goal; protein floor 1.5 g/kg (placeholder).
- The clinician's numbers replace the stage's numbers both ways; movement exclusions lift only with a stage clearance.
- Generic protocol: no gym in R0 only after surgery; without surgery the rest of the body trains at conservative loads.
- Symptom questions as data (per protocol and body area); emergency locks the plan, urgent holds it; path A holds the
  stage, path B goes back one; the check can't be skipped before a recovery session.
- Path B always generic, starting at R0; a recovery is only started by the user; planned recoveries can be edited or
  cancelled.
- R3: recovery tags excluded for its first 4 weeks; R4: conservative for 4 weeks, then finished.

## 8. Left to the builder

- Exact walking progression steps, the catalogue wording and images for the new exercises, how the recovery card fits
  on Home using existing components, how the stage history is drawn, the order of commits.

## 9. Open question for the owner (morning)

**What must be working before the surgery?** The whole design is big (3 tables, tagging all 135 exercises, ~14 new
exercises, the rule-loader change, engine, nutrition, 4+ screens, persona 6, browser tests). Proposed first slice, to
land before the surgery date: path A, microdiscectomy, stages R0–R2, the limits form, walking + rehab plan, the
symptom check with the emergency/urgent screens, recovery nutrition, the Home card with "cleared" button, and the
lumbar tags on the exercises R2 uses. Second slice (during R0–R1, while it isn't needed yet): R3–R4, path B, the
generic protocol, editing/cancelling, the full "Why this plan" view.
