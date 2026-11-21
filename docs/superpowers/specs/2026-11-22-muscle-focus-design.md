# Muscle focus — design (short)

Status: **approved by the owner on 2026-11-21.** To be built after "Choose your split" (it builds on it).

## Why
Advanced lifters want to make one muscle stronger and bigger (example: shoulders), on top of their normal program.

## Approaches considered
1. **More work inside the existing sessions (chosen):** heavy strength work + extra growth volume for the muscle,
   trimmed elsewhere to keep the session length. This matches the Upper/Lower book's weak-point slots.
2. An extra focused session day. Rejected: one more training day, and not described by the books.
3. Both, chosen by the user. Rejected: more to build, with no extra benefit for slice 1.

## Design
- **Who:** intermediate and advanced lifters. Beginners see it disabled, with the books' reason.
- **One muscle at a time**, picked from: shoulders, chest, back, biceps, triceps, quads, hamstrings, glutes, calves.
  It's stored as `profiles.focus_muscle` and `focus_since`. A block lasts 6–8 weeks; after that, Home suggests going
  back to normal or picking another muscle.
- **What changes each week:**
  - **Strength:** one heavy exercise for the muscle at 4–6 reps, placed early in the session, on 2 days a week.
    Example for shoulders: seated dumbbell press.
  - **Growth:** one extra 8–15-rep exercise. Example for shoulders: lateral raise.
  - About 6–8 extra sets a week, kept within the books' weekly sets-per-muscle guidance. The rule lives in
    `training.yaml` `focus`, with `ref`. Values the books don't give are marked `placeholder`.
  - To keep the chosen session length, other muscles lose sets, never below their maintenance volume.
- **Progression:** the existing engine, so the heavy lift adds weight at the top of its rep range.
- **Safety:** injuries filter everything. If the focus muscle's area is injured, the focus is refused, with the reason.
  The focus is paused in recovery stages R0–R2. It works with any split, including one the user chose.
- **Why this plan:** shows the focus, the extra exercises and sets, and the trimmed sets, each with a reason and the
  book source.

## Tests
- Engine: the extra sets land on the right muscle; the heavy exercise comes early in the session; the session length
  is kept; other muscles never drop below maintenance; a beginner is refused; an injured area is refused; the focus is
  paused in recovery.
- API and isolation tests for the new fields.
- E2E: pick "Shoulders", then the next week shows the extra shoulder work (also in Arabic).

## Left to the builder
The exact exercise per muscle (chosen from the catalogue by movement and muscles), the order of the trimmed sets, and
the card wording.
