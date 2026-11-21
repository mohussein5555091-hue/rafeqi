# Choose your split — design (short)

Status: **approved by the owner on 2026-11-21.** To build after recovery mode slice 1.

## Why
People sometimes want a change of pace or to try something new, instead of only the program Rafeqi picks
automatically (`training.template_choice`).

## Approaches considered
1. **Profile → "Your program" cards, switch from next week (chosen).**
2. Switch immediately mid-week. Rejected: it can put the same muscles on two days running and breaks the week's
   progression.
3. A question in onboarding only. Rejected: it doesn't let people change their mind later.

## Design
- **Profile → "Your program":** cards for the five book programs (name, days a week, typical session length, one line on
  its style) plus "Rafeqi's pick" (the automatic choice), with the current program marked. Existing components only.
- **Switching:** tap a card → "Switch from next week". The current week stays; the next week's build uses the chosen
  template. Stored as `profiles.program_choice` (template id or null = automatic) and `program_choice_since` (date).
  One migration; the isolation tests cover it.
- **Days follow the split:** if the chosen program needs other days, show "This program trains N days a week (you
  train M now)", and on confirm update `days_per_week` to the closest days the program offers.
- **Book advice stays visible:** a beginner choosing LPP or Upper/Lower sees the books' advice (Fundamentals first,
  about 2 years of training) before confirming. It informs; it doesn't block.
- **Engine:** `choose_template` returns the chosen template when `program_choice` is set and it exists, with the
  reason `training.template_choice.user`: "Program: {name}, chosen by you on {date}". `uses` gains `program_choice`.
  Swaps "from now on", injuries, equipment and recovery rules all still apply. Start weights for exercises already
  logged come from the person's own logs, as today.
- **Recovery:** the choice is saved, but recovery stages R0–R2 ignore it (walking/rehab or the R2 rules); it applies
  from R3.
- **"Back to Rafeqi's pick"** clears the choice (from next week).

## Tests
- Engine: the chosen template wins; the reason; an unknown id falls back to automatic.
- API: switch, days update, back to automatic, isolation.
- Plans: the switch applies from next week, not this one.
- E2E: Profile → pick LPP → confirm the days note → next week shows Legs/Push/Pull; Arabic.

## Left to the builder
Card wording, the order of the cards, and how the days note is laid out with existing components.
