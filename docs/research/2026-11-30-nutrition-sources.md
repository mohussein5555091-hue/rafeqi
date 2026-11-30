# External sources for the nutrition rules

Compiled 2026-11-30 on branch `feat/nutrition-sources`. It was research only; **the owner then decided S1–S11 the same
day and they were built** (branch `feat/apply-sources`; what changed is listed in `data/REVIEW.md` Part S, "Done").
The verdicts below describe the values *before* those changes.

What was checked: every number in `data/rules/nutrition.yaml`, the calorie and pregnancy parts of
`data/rules/safety.yaml`, and `recovery.nutrition` in `data/rules/recovery.yaml`. Each one was compared with public
consensus statements, government reference values and original papers.

How each source was checked:
- **[read]**: I opened the document and found the quoted sentence in its text. That means the PDF text was extracted
  with `pdftotext`, or the page text was fetched, or the abstract or full text came from the Europe PMC API, which
  holds the same records as PubMed.
- **[not verified]**: I couldn't open it. It isn't counted as a source anywhere below.
- PubMed, NCBI Bookshelf, Wiley (EFSA Journal) and LWW (MSSE) block automated access. I used Europe PMC, the
  organisation's own PDF, or a government copy of the same table instead, and say which one each time.
- Quotes are copied word for word from the source. They are in English, so the app would show its own EN + AR wording,
  as `ref.quote` does today.

Verdicts:
- **SUPPORTS**: the source gives this value, or a stricter or safer one.
- **RANGE**: the source gives a range and the app's value is inside it, sometimes at one end.
- **CONFLICTS**: the source says something different. I say what it says and what I would change.
- **NO SOURCE**: I found nothing solid.

---

## 1. Summary table

| # | Rule (file → key) | Current value | Best source(s) | Verdict |
|---|---|---|---|---|
| 1 | nutrition → `bmr` | Mifflin-St Jeor | Mifflin et al. 1990; Frankenfield et al. 2005 (systematic review, American Dietetic Association) | SUPPORTS |
| 2 | nutrition → `body_fat` | RFM: 64 − 20 × height/waist, + 12 for women | Woolcott & Bergman 2018 | SUPPORTS |
| 3 | nutrition → `body_fat_bmi` | 1.20 × BMI + 0.23 × age − 10.8 × sex − 5.4 | Deurenberg et al. 1991 | SUPPORTS (slightly overestimates in obesity) |
| 4 | nutrition → `activity` (Table 5B, lifters) | 1.2–1.5 / 1.5–1.8 / 1.8–2.0 | FAO/WHO/UNU 2004; EFSA 2013 energy | RANGE (the 1.2 low end is under the published minimum of about 1.4) |
| 5 | nutrition → `activity_standard` (nutrition only) | 1.2 / 1.375 / 1.55 | FAO/WHO/UNU 2004; EFSA 2013 energy | **CONFLICTS** (1.2 and 1.375 are under the lowest published PAL of 1.40) |
| 6 | nutrition → `goal.loseFat` | 10 / 20 / 20 % under (25 % with high body fat) | ISSN diets 2017; NHLBI 1998; Garthe et al. 2011; Helms et al. 2014 | SUPPORTS |
| 7 | nutrition → `goal.buildMuscle` / `strength` | +25 / +15 / +10 % (beginner / intermediate / advanced) | Iraki et al. 2019 | **CONFLICTS** for beginners (25 % is above "~10–20 %"); RANGE for the rest |
| 8 | nutrition → `goal.recomp` / `maintain` | at maintenance | Definition of energy balance (NASEM 2023 energy DRI) | SUPPORTS |
| 9 | nutrition → `goal.kcal_per_kg` | 7,700 kcal per kg | Hall 2008; Hall et al. 2011 | **CONFLICTS** (a known overestimate for leaner people, and it ignores adaptation) |
| 10 | nutrition → `protein` | 1.6 → 1.2 g per lb lean mass (≈ 2.7–3.4 g/kg lean mass, ≈ 1.7–3.0 g/kg body weight) | ISSN protein 2017; Morton et al. 2018; Helms et al. 2014; ACSM/AND/DC 2016 | RANGE while dieting; **CONFLICTS** (above every range) at maintenance or in a surplus for lean people |
| 11 | nutrition → `fat` | 20–35 % of calories, never under 20 % | US DRI AMDR; EFSA 2010; ACSM/AND/DC 2016 | SUPPORTS (exact match) |
| 12 | nutrition → `carbs.min_g` | 50 g floor | US DRI (RDA 130 g); EFSA 2010 | **CONFLICTS** (50 g only prevents ketosis; the RDA is 130 g) |
| 13 | nutrition → `water` | 1 ml per kcal of the target (fluids) | US DRI water 2005; EFSA 2010 water | RANGE (low end; both say "more in heat", and Egypt is hot) |
| 14 | safety → `calorie_floor` | 1,400 kcal (everyone) | NHLBI 1998 | SUPPORTS (stricter than NHLBI for women, inside its range for men); see finding F3 |
| 15 | safety → `max_weekly_loss` | ≤ 0.9 kg and ≤ 1 % of body weight a week | NHLBI 1998; Helms et al. 2014; Garthe et al. 2011 | SUPPORTS |
| 16 | safety → `conservative` | deficit ≤ 15 %, surplus ≤ 150 kcal | none found | NO SOURCE |
| 17 | safety → `pregnancy` | maintenance (no deficit) | EFSA 2013 energy (summary 2017) | **CONFLICTS** (later pregnancy and breastfeeding need +260 to +500 kcal on top of maintenance) |
| 18 | nutrition → `ramadan` | same targets, meals at suhoor and iftar | WHO EMRO Ramadan pages; IDF-DAR 2021 | SUPPORTS (but diabetes needs its own warning, finding F5) |
| 19 | nutrition → `review` (every 14 days, −100 to −250 / +100 to +500, 70 %, 1.5× / 0.5×, 0.2 kg) | as listed | Hall et al. 2011 (background only) | NO SOURCE (book only) |
| 20 | nutrition → `review.maintain_drift_kg` | 0.3 kg a week | none found | NO SOURCE |
| 21 | nutrition → `cardio_counted` | exercise is inside the activity factor | FAO/WHO/UNU 2004; EFSA 2013 (definition of PAL) | SUPPORTS |
| 22 | recovery → `nutrition.protein_floor_g_per_kg` | 1.5 g/kg | ESPEN surgery guideline 2017 | SUPPORTS (ESPEN says per kg of *ideal* body weight) |
| 23 | recovery → `nutrition.fibre_min_g` | 30 g | US DRI (25 / 38 g); EFSA 2010 (25 g); WHO 2023 (≥ 25 g) | RANGE |
| 24 | recovery → `nutrition` maintenance, sitting (× 1.2) | ≈ 24–28 kcal/kg | ESPEN surgery guideline 2017 (25–30 kcal/kg) | RANGE (small women fall just under 25) |

**Totals (24 rules or values):** 11 SUPPORTS, 4 RANGE, 6 CONFLICTS, 3 NO SOURCE. Protein (10) and the surplus (7)
are counted as conflicts because part of their range sits outside the sources.

---

## 2. Rule by rule

### 1. Resting burn: Mifflin-St Jeor (`nutrition.bmr`): SUPPORTS

- **Mifflin MD, St Jeor ST, Hill LA, Scott BJ, Daugherty SA, Koh YO.** A new predictive equation for resting energy
  expenditure in healthy individuals. *Am J Clin Nutr* 1990;51:241–247. doi:10.1093/ajcn/51.2.241. [read, Europe PMC abstract]
  > "REE (males) = 10 x weight (kg) + 6.25 x height (cm) - 5 x age (y) + 5; REE (females) = 10 x weight (kg) + 6.25 x height (cm) - 5 x age (y) - 161."
  > It was derived from "498 healthy subjects … aged 19-78 y", normal-weight and obese.
- **Frankenfield D, Roth-Yousey L, Compher C.** Comparison of predictive equations for resting metabolic rate in healthy
  nonobese and obese adults: a systematic review. *J Am Diet Assoc* 2005;105:775–789. doi:10.1016/j.jada.2005.02.005. [read, abstract]
  > "The Mifflin-St Jeor equation is more likely than the other equations tested to estimate RMR to within 10% of that
  > measured, but noteworthy errors and limitations exist when it is applied to individuals"
- **Notes:** this is the best-supported choice. The same review notes that "older adults and US-residing ethnic minorities
  were underrepresented", and there is no Egyptian validation, so the app is right to call it an estimate that the
  two-weekly review corrects.

### 2. Body fat from height and waist, RFM (`nutrition.body_fat`): SUPPORTS

- **Woolcott OO, Bergman RN.** Relative fat mass (RFM) as a new estimator of whole-body fat percentage. *Sci Rep*
  2018;8:10980. doi:10.1038/s41598-018-29362-1. [read, abstract]
  > "the final selected equation was as follows: 64 - (20 × height/waist circumference) + (12 × sex), named as the relative
  > fat mass (RFM); sex = 0 for men and 1 for women."
- **Notes:** it matches the YAML exactly. It was validated on US NHANES adults (Mexican, European and African
  American), with no Middle Eastern group. A 2026 *Diabetes Care* analysis of 82 low- and middle-income countries
  (doi:10.2337/dc26-0106, [read, abstract]) found that RFM classified diabetes better than BMI, which supports
  preferring the waist when you have it.

### 3. Body fat from BMI, Deurenberg (`nutrition.body_fat_bmi`): SUPPORTS

- **Deurenberg P, Weststrate JA, Seidell JC.** Body mass index as a measure of body fatness: age- and sex-specific
  prediction formulas. *Br J Nutr* 1991;65:105–114. doi:10.1079/bjn19910073. [read, abstract]
  > "In adults the prediction formula was: BF% = 1.20 x BMI + 0.23 x age - 10.8 x sex - 5.4 (R2 0.79, SEE = 4.1% BF%)."
  > "In obese subjects however, the prediction formulas slightly overestimated the BF%."
- **Notes:** it matches the YAML exactly. If the formula overestimates fat in obese people, protein (which uses lean
  mass) comes out a little low for them and fat a little high. That's small, and the waist formula replaces it once
  given.

### 4. Activity factor for lifters, Table 5B (`nutrition.activity`): RANGE

- **FAO/WHO/UNU.** *Human energy requirements*. Report of a Joint FAO/WHO/UNU Expert Consultation, Rome 2001 (FAO Food
  and Nutrition Technical Report Series 1, 2004), ch. 5, Table 5.3. https://www.fao.org/4/y5686e/y5686e07.htm [read]
  > "Sedentary or light activity lifestyle 1.40-1.69; Active or moderately active lifestyle 1.70-1.99; Vigorous or
  > vigorously active lifestyle 2.00-2.40". Footnote: "PAL values > 2.40 are difficult to maintain over a long period of time."
- **EFSA NDA Panel.** Scientific Opinion on Dietary Reference Values for energy. *EFSA Journal* 2013;11(1):3005.
  doi:10.2903/j.efsa.2013.3005. [read, Crossref abstract] Also the EFSA *Dietary Reference Values for nutrients:
  Summary report* 2017, doi:10.2903/sp.efsa.2017.e15121 [read, PDF]:
  > "PAL values of 1.4, 1.6, 1.8 and 2.0, which approximately reflect low active (sedentary), moderately active, active
  > and very active lifestyles."
  > (summary report) "Within the general population, PALs associated with sustainable lifestyles have been observed to
  > range between 1.35 and 2.5".
- **Verdict:** the book's rows sit inside the published PAL range, apart from the very bottom (1.2–1.4 for "mostly
  sitting" at 3 training days). A PAL is total burn divided by resting burn, which is the same thing as the app's
  multiplier.
- **Notes:** 1.2 × resting burn is lower than measured burn in almost any free-living adult. The FAO report calls very
  low expenditure "incompatible with long-term health" (paraphrased by the fetch tool, not a word-for-word quote). The
  review loop corrects a low guess after 2 weeks, so this is a small issue for lifters.

### 5. Activity factor without training (`nutrition.activity_standard`): CONFLICTS

- **Sources:** the same FAO/WHO/UNU 2004 and EFSA 2013 as rule 4.
- **What they say:** the lowest PAL either one uses for a sedentary adult is **1.40**. The app uses **1.2** for "mostly
  sitting" and **1.375** for "on my feet part of the day", both under that. 1.55 for an active job is inside FAO's
  "sedentary or light" band (1.40–1.69), so a physically active job is probably underestimated as well.
- **Where 1.2 / 1.375 / 1.55 come from:** these are the common "Harris-Benedict activity factors" found in textbooks
  and calculators. I couldn't find an original primary paper or a guideline that defines them (**not verified**). Your
  own book (7) p. 46 uses them, but for *exercise days* (1.375 = exercise 1–3 days a week), not for daily activity
  (REVIEW C3).
- **Effect:** for someone at "mostly sitting", 1.2 instead of 1.4 is about 14 % fewer calories. With goal `maintain`,
  that's a hidden deficit of about 250–300 kcal. The `maintain_drift_kg` review will then push calories back up after
  2–4 weeks.
- **What I would change (your call):** use 1.4 / 1.6 / 1.8 (EFSA's own steps), or 1.4 / 1.55 / 1.75 (FAO band
  midpoints), and cite FAO/WHO/UNU 2004 + EFSA 2013 as the source. Then the rule can drop `placeholder: true`.

### 6. Fat-loss deficit (`nutrition.goal.loseFat`): SUPPORTS

- **Aragon AA, Schoenfeld BJ, et al.** International Society of Sports Nutrition position stand: diets and body
  composition. *J Int Soc Sports Nutr* 2017;14:16. doi:10.1186/s12970-017-0174-y. [read, abstract]
  > "Diets primarily focused on fat loss are driven by a sustained caloric deficit. The higher the baseline body fat
  > level, the more aggressively the caloric deficit may be imposed. Slower rates of weight loss can better preserve
  > lean mass (LM) in leaner subjects."
- **NHLBI.** *Clinical Guidelines on the Identification, Evaluation, and Treatment of Overweight and Obesity in Adults*,
  NIH Publication No. 98-4083, Sept 1998 (executive summary). https://www.nhlbi.nih.gov/files/docs/guidelines/ob_gdlns.pdf [read, PDF]
  > "For individuals who are overweight, a deficit or 300 to 500 kcal/day may be more appropriate, providing a weight
  > loss of about 1/2 lb/week."
- **Garthe I, et al.** Effect of two different weight-loss rates on body composition and strength and power-related
  performance in elite athletes. *Int J Sport Nutr Exerc Metab* 2011;21:97–104. doi:10.1123/ijsnem.21.2.97. [read, abstract]
  > "Energy intake was reduced by 19% … in SR" [the slow group]. "athletes who want to gain LBM and increase 1RM strength
  > during a WL period combined with strength training should aim for a weekly BW loss of 0.7%."
- **Verdict:** a 20 % deficit is about what the slow, muscle-sparing group in Garthe 2011 ate (−19 %). Going to 25 %
  only with high body fat matches the ISSN's "the higher the baseline body fat … the more aggressively".

### 7. Muscle-gain surplus (`nutrition.goal.buildMuscle` and `strength`): CONFLICTS for beginners

- **Iraki J, Fitschen P, Espinar S, Helms E.** Nutrition recommendations for bodybuilders in the off-season: a narrative
  review. *Sports (Basel)* 2019;7(7):154. doi:10.3390/sports7070154. [read, full text via Europe PMC]
  > "A hyper-energetic diet (~10–20%) should be consumed with a target weight gain of ~0.25–0.5% of bodyweight/week for
  > novice/intermediate bodybuilders. Advanced bodybuilders should be more conservative with the caloric surplus and
  > weekly weight gain."
- **ISSN diets 2017** (above): "The composition and magnitude of the surplus, as well as training status of the subjects
  can influence the nature of the gains." (Abstract point 4, quoted in part.)
- **Verdict:** intermediate +15 % and advanced +10 % sit inside the range, or at the careful end of it for advanced. A
  beginner's +25 % is above "~10–20 %". The same review does say untrained people can gain mostly lean mass on large
  surpluses, so it isn't unsafe, just more than this source advises.
- **What I would change (your call):** cap beginners at 20 %, or keep the book's 25 % and add a weekly-gain check
  (about 0.25–0.5 % of body weight a week) to the review.

### 8. Recomposition and maintain at maintenance (`goal.recomp`, `goal.maintain`): SUPPORTS

- **NASEM.** *Dietary Reference Intakes for Energy*. National Academies Press, 2023. https://www.nationalacademies.org/read/26818/chapter/2 [read]
  > "The EER equations represent the committee's estimates of energy requirements by age/sex, physical activity, and
  > life-stage group."
- **Notes:** keeping your weight means eating what you burn, so "maintenance" is the definition rather than a choice. It
  is only as good as the maintenance estimate, which is why rule 5 matters for `maintain`.

### 9. 7,700 kcal per kg (`goal.kcal_per_kg`): CONFLICTS (only used for display and the review)

- **Hall KD.** What is the required energy deficit per unit weight loss? *Int J Obes* 2008;32:573–576.
  doi:10.1038/sj.ijo.0803720. [read, abstract]
  > "The rule of thumb approximately matches the predicted energy density of lost weight in obese subjects with an
  > initial body fat above 30 kg but overestimates the cumulative energy deficit required per unit weight loss for
  > people with lower initial body fat."
- **Hall KD, Sacks G, et al.** Quantification of the effect of energy imbalance on bodyweight. *Lancet* 2011;378:826–837.
  doi:10.1016/S0140-6736(11)60812-X. [read, abstract]
  > "the bodyweight response to a change of energy intake is slow, with half times of about 1 year."
- **Verdict:** this is the classic rule of thumb, and both papers say it's only roughly right. Over the 2-week review
  window the error is small compared with water swings. Book (2) p. 64 already warns about it (REVIEW C4).
- **What I would change (your call):** nothing in the numbers. Optionally add Hall 2008 as a source with "approximate"
  in the wording.

### 10. Protein (`nutrition.protein`): RANGE while dieting, CONFLICTS (above every range) otherwise

The app's 1.6 → 1.2 g per **pound of lean mass** works out to about 3.5 → 2.6 g per kg of lean mass. Worked examples
(arithmetic on the YAML, not from a source):

| Person | Estimated body fat | App protein | g/kg body weight | g/kg lean mass |
|---|---|---|---|---|
| Man 75 kg | 10 % | 226 g | 3.0 | 3.35 |
| Man 75 kg | 18 % | 189 g | 2.5 | 3.1 |
| Man 95 kg | 28 % | 186 g | 2.0 | 2.7 |
| Woman 62 kg | 25 % | 142 g | 2.3 | 3.1 |
| Woman 68 kg | 38 % | 114 g | 1.7 | 2.7 |

- **Jäger R, et al.** International Society of Sports Nutrition Position Stand: protein and exercise. *J Int Soc Sports Nutr*
  2017;14:20. doi:10.1186/s12970-017-0177-8. [read, abstract]
  > "an overall daily protein intake in the range of 1.4-2.0 g protein/kg body weight/day (g/kg/d) is sufficient for most
  > exercising individuals" … "Higher protein intakes (2.3-3.1 g/kg/d) may be needed to maximize the retention of lean body
  > mass in resistance-trained subjects during hypocaloric periods."
- **Morton RW, et al.** A systematic review, meta-analysis and meta-regression of the effect of protein supplementation on
  resistance training-induced gains in muscle mass and strength in healthy adults. *Br J Sports Med* 2018;52:376–384.
  doi:10.1136/bjsports-2017-097608. [read, abstract]
  > "Protein supplementation beyond total protein intakes of 1.62 g/kg/day resulted in no further RET-induced gains in FFM."
- **Helms ER, Aragon AA, Fitschen PJ.** Evidence-based recommendations for natural bodybuilding contest preparation:
  nutrition and supplementation. *J Int Soc Sports Nutr* 2014;11:20. doi:10.1186/1550-2783-11-20. [read, abstract]
  > "most but not all bodybuilders will respond best to consuming 2.3-3.1 g/kg of lean body mass per day of protein, 15-30%
  > of calories from fat"
- **Thomas DT, Erdman KA, Burke LM.** Position of the Academy of Nutrition and Dietetics, Dietitians of Canada, and the
  American College of Sports Medicine: Nutrition and Athletic Performance. *J Acad Nutr Diet* 2016;116:501–528
  (also *Med Sci Sports Exerc* 2016;48:543–568, doi:10.1249/MSS.0000000000000852). Read in the Dietitians of Canada
  reprint: https://www.dietitians.ca/DietitiansOfCanada/media/Documents/Resources/noap-position-paper.pdf [read, PDF]
  > "dietary protein intake necessary to support metabolic adaptation, repair, remodeling, and for protein turnover
  > generally ranges from 1.2 to 2.0 g/kg/d. Higher intakes may be indicated for short periods during intensified
  > training or when reducing energy intake."
- **Verdict:**
  - **In a deficit** (`loseFat`): 2.6–3.4 g/kg lean mass matches Helms (2.3–3.1 g/kg lean mass) and the ISSN's
    "2.3–3.1 g/kg/d … during hypocaloric periods". The leanest people sit slightly above it.
  - **At maintenance or in a surplus** (`buildMuscle`, `strength`, `recomp`, `maintain`): the sources' ranges top out at
    2.0–2.2 g/kg body weight, and Morton finds no further gain above about 1.6. Lean men get 2.5–3.0 g/kg, above every
    range. The ISSN abstract even reports "novel evidence that suggests higher protein intakes (>3.0 g/kg/d) may have
    positive effects on body composition" in trained people, so for healthy users this is more than needed rather than
    a known harm. It does take calories away from carbs, which fuel training.
- **Safety gap (finding F6):** none of these numbers apply to people with kidney disease. **KDIGO 2024 Clinical Practice
  Guideline for the Evaluation and Management of CKD**, *Kidney Int* 2024;105(4S):S117–S314,
  doi:10.1016/j.kint.2023.10.018 (PDF from kdigo.org) [read]:
  > "Recommendation 3.3.1.1: We suggest maintaining a protein intake of 0.8 g/kg body weight/d in adults with CKD G3–G5 (2C)."
  The health check doesn't ask about kidney disease (`Health` has heart, diabetes, pregnancy, surgery, medication).
- **What I would change (your call):** (a) keep the book's slide in a deficit, and use about 1.6–2.2 g/kg body weight
  (Morton, Iraki) at maintenance or in a surplus; or keep it as it is and add these sources as "range" context. (b) Add
  a kidney-disease question that sends the person to a doctor and doesn't raise protein.

### 11. Fat 20–35 %, never under 20 % (`nutrition.fat`): SUPPORTS (exact)

- **US Institute of Medicine DRIs** (*Dietary Reference Intakes for Energy, Carbohydrate, Fiber, Fat, Fatty Acids,
  Cholesterol, Protein, and Amino Acids*, 2002/2005). Read in Health Canada's official reprint of the DRI tables:
  https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/dietary-reference-intakes/tables/reference-values-macronutrients-dietary-reference-intakes-tables-2005.html [read]
  > Acceptable Macronutrient Distribution Ranges (AMDRs), adults: "carbohydrate 45–65%, protein 10–35%, fat 20–35%".
- **EFSA 2010 fats opinion** (doi:10.2903/j.efsa.2010.1461), read in the EFSA summary report 2017 [read, PDF]:
  > "The Panel proposes to set for adults a lower bound of the Reference Intake range of 20 E% and an upper bound of 35 E%"
- **ACSM/AND/DC 2016** [read, PDF]:
  > "For most athletes, fat intakes … typically range from 20% to 35% of total energy intake." "Athletes should be
  > discouraged from chronic implementation of fat intakes below 20% of energy intake".
- **Note:** WHO advises "30% of total energy intake or less" for adults
  (https://www.who.int/news/item/17-07-2023-who-updates-guidelines-on-fats-and-carbohydrates [read]). People with high
  body fat get up to 35 % in the app, which is still inside the IOM and EFSA ranges but above WHO's limit.

### 12. Carbs as the remainder, 50 g floor (`nutrition.carbs.min_g`): CONFLICTS

- **IOM DRIs via Health Canada** (above) [read]: carbohydrate **RDA 130 g/day** for adults; AMDR 45–65 %.
- **EFSA 2010 carbohydrates and fibre** (doi:10.2903/j.efsa.2010.1462), summary report 2017 [read, PDF]:
  > "Generally, an intake of 50 to 100 g per day will prevent ketosis. An intake of 130 g per day for both children
  > (> 1 year) and adults has been estimated to be sufficient to cover the needs of glucose for the brain."
  > "the Panel proposes 45 to 60 E% as the Reference Intake range for carbohydrates".
- **ACSM/AND/DC 2016** [read, PDF]: carbohydrate targets "3-5 g/kg" for a "moderate exercise program (e.g., ~1 h/d)".
- **Verdict:** 50 g is the bottom of "prevents ketosis", not an adequate intake. With high protein, carbs often land
  around 30–40 % of calories, under the AMDR. For example, a 68 kg woman at the 1,400 kcal floor gets about 118 g
  (34 %), under the 130 g RDA.
- **What I would change (your call):** raise `min_g` to 130 (the RDA). When that doesn't fit, take the room from fat
  down to its 20 % floor, as the code already does, and then from protein down to about 1.6 g/kg body weight
  (Morton).

### 13. Water, 1 ml per kcal (`nutrition.water`): RANGE (low end)

- **IOM 2005.** *Dietary Reference Intakes for Water, Potassium, Sodium, Chloride, and Sulfate*. Summary:
  https://www.nationalacademies.org/read/10925/chapter/2 [read]
  > "The AI for total water intake for young men and women (19 through 30 years) is 3.7 L and 2.7 L per day,
  > respectively." "Approximately 80 percent of total water intake comes from drinking beverages and water." "Higher
  > intakes of total water will be required for those who are physically active or who are exposed to hot environments."
- **EFSA 2010 water** (doi:10.2903/j.efsa.2010.1459), summary report 2017 [read, PDF]:
  > "Adequate total water intakes for females would have to be 2.0 L/day (95th percentile 3.1 L) and for males 2.5 L/day
  > (95th percentile 4.0 L)". "These adequate intakes apply only to conditions of moderate environmental temperature and
  > moderate physical activity levels (PAL = 1.6)."
- **Comparison:** "total water" includes food (about 20 %). So the drinks part is about 3.0 L (men) and 2.2 L (women)
  for the IOM, and about 2.0 L and 1.6 L for EFSA. The app's 1 ml/kcal gives about 2.5–3 L for a 2,500–3,000 kcal man
  (fine) but only **1.5 L for someone at 1,400 kcal**, under the IOM figure and at EFSA's level. Both sources say more
  is needed in heat, and most of Egypt is hot for half the year.
- **The 1 ml/kcal rule itself:** it is usually traced to the US *Recommended Dietary Allowances* 10th ed. (NRC 1989),
  but the NAP page wouldn't load (**not verified**).
- **What I would change (your call):** keep 1 ml/kcal with a floor of 2.0 L (women) / 2.5 L (men) of drinks, or show
  "at least 2 L" plus the heat note, citing EFSA + IOM.

### 14. Calorie floor 1,400 kcal (`safety.calorie_floor`): SUPPORTS

- **NHLBI 1998** [read, PDF]:
  > "A patient may choose a diet of 1,000 to 1,200 kcal/day for women and 1,200 to 1,500 kcal/day for men."
- **ACSM/AND/DC 2016** [read, PDF] (energy availability, EA):
  > "a chronic reduction in EA, (particularly below 30 kcal/kg FFM/d) was associated with impairments of a variety of
  > body functions."
- **Verdict:** 1,400 for everyone is stricter than NHLBI for women and inside NHLBI's range for men. That is safe
  without medical supervision.
- **Finding F3 (from the code):** the floor is applied after the goal, so a small, older, mostly-sitting woman can
  have a maintenance under 1,400. For example, 50 kg, 150 cm, 60 years: resting burn about 976 × 1.2 = about
  1,170 kcal. "Lose fat" then gives her 1,400 kcal, which is a **surplus**. With rule 5's 1.4 factor her maintenance
  would be about 1,370, still under the floor. Options: cap the floor at maintenance (no deficit possible, and say so),
  or keep it as it is and tell her to see a dietitian.

### 15. Maximum weekly loss (`safety.max_weekly_loss`): SUPPORTS

- **NHLBI 1998** [read, PDF]:
  > "The panel recommends as an initial goal the loss of 10 percent of baseline weight, to be lost at a rate of 1 to 2
  > lb/week, establishing an energy deficit of 500 to 1,000 kcal/day."
- **Helms et al. 2014** [read]: "bodyweight losses of approximately 0.5 to 1%/wk to maximize muscle retention".
- **Garthe et al. 2011** [read]: 0.7 %/week preserved lean mass better than 1.4 %/week.
- **Verdict:** "≤ 0.9 kg and ≤ 1 %" is the top of both ranges.

### 16. Health-flag limits (`safety.conservative`: deficit ≤ 15 %, surplus ≤ 150 kcal): NO SOURCE

I found no guideline that gives a number for "any yes in a health screen". It's a sensible Rafeqi safety rule and
it's labelled as one. The closest is NHLBI's 300–500 kcal/day for people who are only overweight, which a 15 %
deficit usually is.

### 17. Pregnancy and the 6 months after birth (`safety.pregnancy`): CONFLICTS

- **EFSA 2013 energy**, summary report 2017 [read, PDF]:
  > "the average additional energy requirement for pregnancy is … approximately 0.29 MJ/day (70 kcal/day), 1.1 MJ/day
  > (260 kcal/day) and 2.1 MJ/day (500 kcal/day) during the first, second and third trimesters, respectively"
  > "For women exclusively breastfeeding during the first six months after birth, the additional energy requirement
  > during lactation was estimated factorially as 2.1 MJ/day (500 kcal/day) over pre-pregnancy requirements"
- **Verdict:** "no deficit" points the right way, but **maintenance is too little** in the 2nd and 3rd trimesters and
  while breastfeeding, by about 260–500 kcal. The app's protein, fibre and water also don't change. This is a
  safety-related conflict.
- **What I would change (your call):** the simplest safe option is no nutrition plan during pregnancy or
  breastfeeding, with the message "please follow your doctor or midwife". The other option is to ask the trimester or
  breastfeeding status and add EFSA's extra energy.

### 18. Ramadan (`nutrition.ramadan`): SUPPORTS (with one safety gap)

- **WHO Regional Office for the Eastern Mediterranean (EMRO).** "Ramadan 2026: A time for health"
  https://www.emro.who.int/media/media-events/ramadan-2026.html and "Stay healthy during Ramadan"
  https://www.emro.who.int/noncommunicable-diseases/campaigns/stay-healthy-during-ramadan.html [read, page text via curl]
  > "ensure Iftar and Suhoor meals are healthy and balanced and contain all necessary nutrients … delay Suhoor till as
  > late as is practical; and be aware of dehydration and drink sufficient water after meals." (advice for pregnant and
  > breastfeeding women)
  > "To keep healthy, diabetics should: consult a doctor before Ramadan to develop a safe fasting plan or appropriate
  > alternatives; measure sugar regularly, even during fasting" … "More than 9 million people in Egypt have diabetes"
  > "People with type 1 diabetes are generally advised not to" fast (page text cut off there).
- **Hassanein M, et al. (IDF and DAR International Alliance).** Diabetes and Ramadan: Practical guidelines 2021.
  *Diabetes Res Clin Pract* 2022;185:109185. doi:10.1016/j.diabres.2021.109185. [read, abstract]
  > "It is of paramount importance that people with diabetes that fast are given the appropriate guidance and receive
  > proper care."
- **Verdict:** keeping the daily targets and moving the meals to suhoor and iftar matches WHO EMRO's advice (balanced
  meals, nothing about changing calories). Neither source gives numbers for healthy adults, and I found no consensus
  on splitting calories between suhoor and iftar for people without diabetes.
- **Finding F5:** when `fasting` includes Ramadan **and** the health check says diabetes, the app shows only the
  general "check with your doctor" line. WHO EMRO and IDF-DAR say diabetes needs a medical fasting plan. Options: a
  specific Ramadan + diabetes message (EN + AR), and a hydration tip on Ramadan days ("drink water between iftar and
  suhoor").
- **Not verified:** the fixed suhoor 03:30 / iftar 18:00 against Cairo prayer times. Ramadan moves through the year,
  so a fixed iftar time will be wrong by up to about an hour in some years.

### 19 and 20. Calorie review steps and the maintain drift (`nutrition.review`): NO SOURCE

The 14-day interval and the −100 to −250 / +100 to +500 steps come from book (2) ch. 6. I found no guideline giving
step sizes for self-adjusting calories. The thresholds (70 % adherence, 1.5× / 0.5×, 0.2 kg noise, 0.3 kg weekly
drift) are app settings. Hall et al. 2011 (rule 9) is useful background: weight responds slowly to calorie changes
and needs weekly averages, not single weigh-ins. The app already does that.

### 21. Cardio is inside the activity factor (`nutrition.cardio_counted`): SUPPORTS

- **EFSA summary report 2017** [read, PDF]: PAL is "defined as the ratio of TEE to REE per 24 hours and reflects the part
  of TEE that is due to physical activity. Accordingly, TEE is predicted as PAL x REE."
- A 24-hour PAL covers all activity, exercise included, so adding cardio calories on top would count them twice.

### 22. Healing protein floor 1.5 g/kg (`recovery.nutrition.protein_floor_g_per_kg`): SUPPORTS (with notes)

- **Weimann A, et al.** ESPEN guideline: Clinical nutrition in surgery. *Clin Nutr* 2017;36:623–650.
  doi:10.1016/j.clnu.2017.02.013. PDF: https://www.espen.org/files/ESPEN-guideline_Clinical-nutrition-in-surgery.pdf [read, PDF]
  > "The energy and protein requirements can be estimated with 25–30 kcal/kg and 1.5 g/kg ideal body weight [105]."
- **Weimann A, et al.** ESPEN guideline on clinical nutrition in surgery: Update 2025. *Clin Nutr* 2025;53:222–261.
  doi:10.1016/j.clnu.2025.08.029 (the URL already in `recovery.yaml`) [read, PDF]
  > "Avoidance of any nutritional therapy bears the risk of underfeeding during the postoperative course after major
  > surgery. Considering that malnutrition and underfeeding are risk factors for postoperative complications,
  > nutritional therapy is mandatory for any surgical patient at nutritional risk"
  I searched the whole 2025 text and found no per-kg protein figure, so **the 1.5 g/kg comes from the 2017 guideline**.
- **ACSM/AND/DC 2016** [read, PDF]:
  > "In cases of energy restriction or sudden inactivity as occurs as a result of injury, elevated protein intakes as
  > high as 2.0 g/kg/day or higher … may be advantageous in preventing FFM loss."
- **Verdict:** 1.5 g/kg is ESPEN's figure. This lets `protein_floor_g_per_kg` leave `placeholder_fields`, if you want.
  Three notes:
  1. ESPEN says per kg of **ideal** body weight, and the app uses actual weight, so obese users get more. That's harmless.
  2. ESPEN's figure is for surgical patients who need nutrition support, mostly after major surgery. A microdiscectomy
     patient usually eats normally, so the floor is a safety net. The app's normal protein (rule 10) is usually higher
     anyway.
  3. The current `ref` cites the 2025 update and its quote is about under-feeding. The number itself should cite 2017.

### 23. Healing fibre minimum 30 g (`recovery.nutrition.fibre_min_g`): RANGE

- **IOM via Health Canada** [read]: total fibre AI "38 g/day for men; 25 g/day for women", "based on 14 g/1000 kcal".
- **EFSA 2010** [read, summary PDF]: "dietary fibre intakes of 25 g per day to be adequate for normal laxation in adults".
- **WHO 2023** *Carbohydrate intake for adults and children: WHO guideline* (https://www.who.int/publications/i/item/9789240073593),
  read on the WHO news page and the healthy-diet fact sheet [read]: "at least 25 grams of naturally occurring dietary
  fibre per day".
- **Verdict:** 30 g sits between the women's and men's values. EFSA's reason for its value is bowel function, which
  is the app's own reason (constipation from painkillers).
- **Not found:** a guideline giving fibre for opioid-induced constipation after surgery. Leave it as general adult
  guidance, or use IOM's 14 g per 1,000 kcal so that it scales with calories.

### 24. Healing calories at maintenance for a sitting day (`recovery.nutrition`): RANGE

- **ESPEN 2017** (above): "25–30 kcal/kg".
- **Arithmetic:** for a 75 kg man (30 y, 175 cm), 1.2 × 1,699 = about 2,040 kcal, which is 27 kcal/kg (inside). For a
  68 kg woman (35 y, 165 cm), 1.2 × 1,375 = about 1,650 kcal, which is 24 kcal/kg (just under). Moving the sitting
  factor to 1.4 (rule 5) would put both inside.

---

## 3. Gaps: things the app doesn't have a rule for, with a source ready

- **General fibre target.** The app only sets fibre while healing. WHO 2023 (≥ 25 g), EFSA (25 g) and IOM (14 g per
  1,000 kcal) all give one. The meal planner already supports `fiber_min_g`.
- **Free sugars.** WHO healthy-diet fact sheet (https://www.who.int/news-room/fact-sheets/detail/healthy-diet, updated
  Jan 2026) [read]: "The consumption of free sugars should be limited to less than 10% of total daily energy intake".
  The treats are already excluded. A weekly check on the recipes would be cheap.
- **Salt.** The same fact sheet [read]: "In adults, salt intake should be limited to less than 5 grams per day". Egyptian
  staples (gebna, pickles, bread) are salty. The foods table has sodium from USDA, so this could be checked.
- **Kidney disease** (F6, rule 10): add a health-check question.
- **Egypt-specific guidance.** An FAO document confirms that "With support from the United Nations Children's Fund
  (UNICEF), NNI produced food-based dietary guidelines for Egypt" (https://www.fao.org/4/a0442e/a0442e0b.htm [read]).
  I couldn't find the guidelines' text, a date or the NNI food composition tables online (**not found**). FAO's
  country page for Egypt returned 404. If you can get a copy from the NNI (Cairo), it would be the best local source
  for bread, ful and portion sizes.

## 4. What I could NOT find a good source for

1. Where the 1.2 / 1.375 / 1.55 activity multipliers come from (not in any guideline I could open; FAO/EFSA use 1.4+).
2. The 1 ml per kcal water rule's original source (NRC 1989; the NAP page didn't load).
3. Health-flag numbers (15 % deficit, 150 kcal surplus).
4. Calorie-review step sizes, adherence threshold, too-fast/too-slow factors, the 0.2 kg noise and the 0.3 kg maintain
   drift.
5. Ramadan calorie split for healthy adults, and Cairo prayer times for the meal clock.
6. Fibre for opioid-induced constipation after spine surgery.
7. Egypt's NNI food-based dietary guidelines and food composition tables (they exist but aren't online).
8. ACSM/AND/DC 2016: the journal sites (LWW, Elsevier) were blocked. I read the official Dietitians of Canada reprint,
   which says "Permission to reprint in its entirety", so the quotes are verified but the page numbers are the
   reprint's.

## 5. How trustworthy is each type of source (plain language)

Think of it as test evidence. Some sources are a whole regression suite run by many teams, and some are one person's
manual check.

- **Government reference values (US/Canada DRIs, EFSA, WHO).** Large expert panels review all the evidence, show how
  they got each number, and are reviewed in public. They are written for the *general healthy population*, so they are
  the safest base for minimums and limits (fibre, water, carb RDA, fat range). They are slow to update: some are from
  2002–2010.
- **Clinical guidelines (ESPEN, KDIGO, NHLBI, IDF-DAR).** These are the same kind of panel, but for patients. Each
  recommendation carries a grade, for example KDIGO "2C" means a weak suggestion on low-certainty evidence. Use them
  for their patient group (surgery, kidney disease, diabetes) and not beyond it.
- **Position stands by professional societies (ISSN; ACSM with the Academy of Nutrition and Dietetics and Dietitians of
  Canada).** These are expert reviews for athletes and people who train. ACSM/AND/DC is the most conservative and
  widely accepted. The ISSN is respected but closer to sports-supplement circles, and its upper protein numbers are
  more generous.
- **Systematic reviews and meta-analyses (Morton 2018, Frankenfield 2005).** These pool many trials with a fixed
  method, like combining many test runs. They are strong for one specific question, such as "how much protein before
  muscle gain plateaus".
- **Original papers behind formulas (Mifflin 1990, Deurenberg 1991, Woolcott 2018).** They tell you exactly what the
  formula is and who it was tested on. Accuracy for an individual is about ±10 %, and none were tested on Egyptians.
- **Single trials and narrative reviews (Garthe 2011, Helms 2014, Iraki 2019).** Useful for gym-specific details no
  guideline covers (rate of loss, size of the surplus). They are written by a few experts, so they are weaker than
  everything above.
- **Your fitness books.** They are coaching advice, often drawn from the sources above. Where a book and a
  guideline agree (fat 20–35 %, 1–2 lb a week), you can cite both. Where they disagree (activity factors, carb floor,
  pregnancy), the guideline should usually win on safety.

---

## 6. Proposal (not applied): showing external sources in the app

### 6.1 YAML shape

A `sources:` list next to the existing `ref` (the book). `ref` stays as it is. `sources` holds the external checks.
Each entry has:

```yaml
sources:
  - title: "…"                 # paper or document title
    org: "…"                   # society/agency, or first author + "et al."
    year: 2017
    doi: "10.…"                # or url: (one of the two required)
    quote:                     # 1–2 sentences, our own EN + AR wording of the exact quote kept in the research doc
      en: "…"
      ar: "…"
    supports: exact | range | conflicts
    note: {en: "…", ar: "…"}   # optional: e.g. "per kg of ideal body weight"
```

Loader checks to add (with tests). Every entry has `title`, `org`, `year`, a `doi` or `url`, both quote languages, and
`supports` is one of the three words. A rule with only `sources` and no book `ref` can drop `placeholder: true` once
at least one source is `exact` or `range`. The existing price/brand check covers these fields too.

### 6.2 The exact entries I would add (wording to be put into Egyptian Arabic by you)

```yaml
# nutrition.yaml → bmr
sources:
  - title: "A new predictive equation for resting energy expenditure in healthy individuals"
    org: "Mifflin MD, St Jeor ST et al. (Am J Clin Nutr)"
    year: 1990
    doi: "10.1093/ajcn/51.2.241"
    quote:
      en: "Resting burn is 10 × weight (kg) + 6.25 × height (cm) − 5 × age, plus 5 for men or minus 161 for women."
      ar: "الحرق وقت الراحة = ١٠ × الوزن (كجم) + ٦٫٢٥ × الطول (سم) − ٥ × السن، زائد ٥ للرجالة أو ناقص ١٦١ للستات."
    supports: exact
  - title: "Comparison of predictive equations for resting metabolic rate in healthy nonobese and obese adults: a systematic review"
    org: "Frankenfield D et al. (J Am Diet Assoc)"
    year: 2005
    doi: "10.1016/j.jada.2005.02.005"
    quote:
      en: "Of the common formulas, Mifflin-St Jeor most often estimates resting burn within 10% of the measured value."
      ar: "من المعادلات الشائعة، ميفلين-سانت جيور هي الأكتر اللي بتقدّر الحرق وقت الراحة في حدود ١٠٪ من القياس الحقيقي."
    supports: exact

# nutrition.yaml → body_fat
sources:
  - title: "Relative fat mass (RFM) as a new estimator of whole-body fat percentage"
    org: "Woolcott OO, Bergman RN (Sci Rep)"
    year: 2018
    doi: "10.1038/s41598-018-29362-1"
    quote:
      en: "Body fat % is estimated as 64 − 20 × height ÷ waist, plus 12 for women; it was more accurate than BMI."
      ar: "نسبة الدهون = ٦٤ − ٢٠ × الطول ÷ الوسط، زائد ١٢ للستات؛ وطلعت أدق من مؤشر كتلة الجسم."
    supports: exact

# nutrition.yaml → body_fat_bmi
sources:
  - title: "Body mass index as a measure of body fatness: age- and sex-specific prediction formulas"
    org: "Deurenberg P et al. (Br J Nutr)"
    year: 1991
    doi: "10.1079/bjn19910073"
    quote:
      en: "Body fat % = 1.20 × BMI + 0.23 × age − 10.8 × sex − 5.4; it slightly overestimates body fat in people with obesity."
      ar: "نسبة الدهون = ١٫٢ × مؤشر كتلة الجسم + ٠٫٢٣ × السن − ١٠٫٨ × النوع − ٥٫٤؛ وبتزوّد التقدير شوية عند اللي عندهم سمنة."
    supports: exact

# nutrition.yaml → activity and activity_standard (same two entries; activity: range, activity_standard: conflicts until changed)
sources:
  - title: "Human energy requirements (Joint FAO/WHO/UNU Expert Consultation), Table 5.3"
    org: "FAO, WHO, UNU"
    year: 2004
    url: "https://www.fao.org/4/y5686e/y5686e07.htm"
    quote:
      en: "Daily burn is resting burn times 1.40–1.69 for a sedentary or light lifestyle, 1.70–1.99 for an active one and 2.00–2.40 for a vigorous one."
      ar: "الحرق اليومي = الحرق وقت الراحة × ١٫٤٠–١٫٦٩ لحياة قليلة الحركة، و١٫٧٠–١٫٩٩ لحياة نشيطة، و٢٫٠٠–٢٫٤٠ لحياة نشاطها عالي."
    supports: conflicts      # activity_standard (1.2 / 1.375 under 1.40); "range" for activity
  - title: "Scientific Opinion on Dietary Reference Values for energy"
    org: "EFSA NDA Panel"
    year: 2013
    doi: "10.2903/j.efsa.2013.3005"
    quote:
      en: "Energy needs use activity levels of 1.4, 1.6, 1.8 and 2.0 times resting burn, from low active (sedentary) to very active."
      ar: "احتياج الطاقة بيستخدم مستويات نشاط ١٫٤ و١٫٦ و١٫٨ و٢٫٠ × الحرق وقت الراحة، من قليل الحركة لنشيط جدًا."
    supports: conflicts

# nutrition.yaml → goal (loseFat)
sources:
  - title: "International Society of Sports Nutrition position stand: diets and body composition"
    org: "ISSN (Aragon AA et al.)"
    year: 2017
    doi: "10.1186/s12970-017-0174-y"
    quote:
      en: "Fat loss is driven by a sustained calorie deficit; the higher your body fat, the bigger the deficit can be, and slower loss keeps more muscle in leaner people."
      ar: "خسارة الدهون بتيجي من نقص سعرات مستمر؛ كل ما الدهون أعلى ممكن النقص يبقى أكبر، والنزول الأبطأ بيحافظ على عضل أكتر عند الرفيعين."
    supports: exact
  - title: "Effect of two different weight-loss rates on body composition and strength and power-related performance in elite athletes"
    org: "Garthe I et al. (Int J Sport Nutr Exerc Metab)"
    year: 2011
    doi: "10.1123/ijsnem.21.2.97"
    quote:
      en: "Athletes who ate about 19% under their needs and lost 0.7% of body weight a week kept and even gained muscle; faster loss did not."
      ar: "الرياضيين اللي أكلوا حوالي ١٩٪ أقل من احتياجهم ونزلوا ٠٫٧٪ من وزنهم في الأسبوع حافظوا على عضلهم وزوّدوه كمان؛ النزول الأسرع ماعملش كده."
    supports: exact

# nutrition.yaml → goal (buildMuscle / strength)
sources:
  - title: "Nutrition recommendations for bodybuilders in the off-season: a narrative review"
    org: "Iraki J et al. (Sports)"
    year: 2019
    doi: "10.3390/sports7070154"
    quote:
      en: "Eat about 10–20% over maintenance to gain about 0.25–0.5% of body weight a week as a novice or intermediate; advanced lifters should use a smaller surplus."
      ar: "كُل حوالي ١٠–٢٠٪ فوق الثبات عشان تزيد حوالي ٠٫٢٥–٠٫٥٪ من وزنك في الأسبوع لو مبتدئ أو متوسط؛ والمتقدّم يزوّد أقل."
    supports: range          # conflicts for beginner (25%)

# nutrition.yaml → goal (kcal_per_kg)
sources:
  - title: "What is the required energy deficit per unit weight loss?"
    org: "Hall KD (Int J Obes)"
    year: 2008
    doi: "10.1038/sj.ijo.0803720"
    quote:
      en: "The 3,500 kcal per pound rule roughly fits people with a lot of body fat but overestimates the deficit needed for leaner people."
      ar: "قاعدة ٣٥٠٠ سعرة لكل رطل مناسبة تقريبًا للي عندهم دهون كتير، لكنها بتبالغ في النقص المطلوب للأرفع."
    supports: conflicts
    note: {en: "Used only for the expected weekly change.", ar: "بتُستخدم بس للتغيير المتوقع كل أسبوع."}

# nutrition.yaml → protein
sources:
  - title: "International Society of Sports Nutrition Position Stand: protein and exercise"
    org: "ISSN (Jäger R et al.)"
    year: 2017
    doi: "10.1186/s12970-017-0177-8"
    quote:
      en: "1.4–2.0 g of protein per kg a day is enough for most people who train; 2.3–3.1 g/kg may help keep muscle while dieting."
      ar: "١٫٤–٢٫٠ جم بروتين لكل كيلو في اليوم كفاية لأغلب اللي بيتمرنوا؛ و٢٫٣–٣٫١ جم/كجم ممكن يساعد تحافظ على العضل وانت عامل دايت."
    supports: range
  - title: "A systematic review, meta-analysis and meta-regression of the effect of protein supplementation on resistance training-induced gains in muscle mass and strength in healthy adults"
    org: "Morton RW et al. (Br J Sports Med)"
    year: 2018
    doi: "10.1136/bjsports-2017-097608"
    quote:
      en: "Above about 1.6 g of protein per kg a day, extra protein gave no further muscle gain from training."
      ar: "فوق حوالي ١٫٦ جم بروتين لكل كيلو في اليوم، البروتين الزيادة ماادّاش عضل أكتر من التمرين."
    supports: conflicts      # for lean people at maintenance or in a surplus
  - title: "Evidence-based recommendations for natural bodybuilding contest preparation: nutrition and supplementation"
    org: "Helms ER et al. (J Int Soc Sports Nutr)"
    year: 2014
    doi: "10.1186/1550-2783-11-20"
    quote:
      en: "While dieting, most lifters do best on 2.3–3.1 g of protein per kg of lean mass a day."
      ar: "وانت عامل دايت، أغلب اللي بيلعبوا حديد بيبقوا أحسن على ٢٫٣–٣٫١ جم بروتين لكل كيلو من الكتلة الصافية في اليوم."
    supports: range

# nutrition.yaml → fat
sources:
  - title: "Dietary Reference Intakes: Acceptable Macronutrient Distribution Ranges"
    org: "US Institute of Medicine (Health Canada DRI tables)"
    year: 2005
    url: "https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/dietary-reference-intakes/tables/reference-values-macronutrients-dietary-reference-intakes-tables-2005.html"
    quote:
      en: "Adults should get 20–35% of their calories from fat."
      ar: "الكبار المفروض ياخدوا ٢٠–٣٥٪ من سعراتهم من الدهون."
    supports: exact
  - title: "Scientific Opinion on Dietary Reference Values for fats"
    org: "EFSA NDA Panel"
    year: 2010
    doi: "10.2903/j.efsa.2010.1461"
    quote:
      en: "The reference range for total fat in adults is 20–35% of energy."
      ar: "المدى المرجعي للدهون عند الكبار ٢٠–٣٥٪ من الطاقة."
    supports: exact
  - title: "Nutrition and Athletic Performance (joint position)"
    org: "Academy of Nutrition and Dietetics, Dietitians of Canada, ACSM"
    year: 2016
    doi: "10.1016/j.jand.2015.12.006"
    quote:
      en: "Fat usually makes up 20–35% of an athlete's calories, and going below 20% for long periods is discouraged."
      ar: "الدهون عادةً ٢٠–٣٥٪ من سعرات الرياضي، والنزول تحت ٢٠٪ لفترات طويلة مش مستحب."
    supports: exact

# nutrition.yaml → carbs
sources:
  - title: "Dietary Reference Intakes: macronutrients (RDA and AMDR)"
    org: "US Institute of Medicine (Health Canada DRI tables)"
    year: 2005
    url: "https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/dietary-reference-intakes/tables/reference-values-macronutrients-dietary-reference-intakes-tables-2005.html"
    quote:
      en: "Adults need at least 130 g of carbohydrate a day, and 45–65% of calories from carbs is the accepted range."
      ar: "الكبار محتاجين على الأقل ١٣٠ جم كربوهيدرات في اليوم، والمدى المقبول ٤٥–٦٥٪ من السعرات."
    supports: conflicts      # min_g 50
  - title: "Scientific Opinion on Dietary Reference Values for carbohydrates and dietary fibre"
    org: "EFSA NDA Panel"
    year: 2010
    doi: "10.2903/j.efsa.2010.1462"
    quote:
      en: "50–100 g of carbs a day prevents ketosis, and about 130 g covers the brain's need for glucose."
      ar: "٥٠–١٠٠ جم كربوهيدرات في اليوم بيمنعوا الكيتوزس، وحوالي ١٣٠ جم بيغطوا احتياج المخ من الجلوكوز."
    supports: conflicts

# nutrition.yaml → water
sources:
  - title: "Dietary Reference Intakes for Water, Potassium, Sodium, Chloride, and Sulfate"
    org: "US Institute of Medicine"
    year: 2005
    url: "https://www.nationalacademies.org/read/10925/chapter/2"
    quote:
      en: "Adequate total water is 3.7 L a day for men and 2.7 L for women, about 80% of it from drinks, and more in heat or with exercise."
      ar: "المية الكافية ٣٫٧ لتر في اليوم للرجالة و٢٫٧ للستات، حوالي ٨٠٪ منها من المشروبات، وأكتر في الحر أو مع التمرين."
    supports: range
  - title: "Scientific Opinion on Dietary Reference Values for water"
    org: "EFSA NDA Panel"
    year: 2010
    doi: "10.2903/j.efsa.2010.1459"
    quote:
      en: "Adequate total water is 2.0 L a day for women and 2.5 L for men in moderate temperatures; heat and exercise need more."
      ar: "المية الكافية ٢ لتر في اليوم للستات و٢٫٥ للرجالة في جو معتدل؛ الحر والتمرين محتاجين أكتر."
    supports: range

# safety.yaml → calorie_floor
sources:
  - title: "Clinical Guidelines on the Identification, Evaluation, and Treatment of Overweight and Obesity in Adults"
    org: "NHLBI (US National Institutes of Health)"
    year: 1998
    url: "https://www.nhlbi.nih.gov/files/docs/guidelines/ob_gdlns.pdf"
    quote:
      en: "Low-calorie diets of 1,000–1,200 kcal a day for women and 1,200–1,500 for men are used under medical care."
      ar: "الأنظمة قليلة السعرات ١٠٠٠–١٢٠٠ سعرة في اليوم للستات و١٢٠٠–١٥٠٠ للرجالة بتُستخدم تحت إشراف طبي."
    supports: exact          # 1,400 is at or above both

# safety.yaml → max_weekly_loss
sources:
  - title: "Clinical Guidelines on the Identification, Evaluation, and Treatment of Overweight and Obesity in Adults"
    org: "NHLBI (US National Institutes of Health)"
    year: 1998
    url: "https://www.nhlbi.nih.gov/files/docs/guidelines/ob_gdlns.pdf"
    quote:
      en: "Aim to lose weight at 1 to 2 pounds a week."
      ar: "الهدف إنك تنزل رطل لـ ٢ رطل في الأسبوع."
    supports: exact
  - title: "Evidence-based recommendations for natural bodybuilding contest preparation: nutrition and supplementation"
    org: "Helms ER et al. (J Int Soc Sports Nutr)"
    year: 2014
    doi: "10.1186/1550-2783-11-20"
    quote:
      en: "Losing about 0.5–1% of body weight a week keeps the most muscle."
      ar: "النزول حوالي ٠٫٥–١٪ من وزنك في الأسبوع بيحافظ على أكبر قدر من العضل."
    supports: exact

# safety.yaml → pregnancy
sources:
  - title: "Scientific Opinion on Dietary Reference Values for energy"
    org: "EFSA NDA Panel"
    year: 2013
    doi: "10.2903/j.efsa.2013.3005"
    quote:
      en: "Pregnancy needs about 70, 260 and 500 extra kcal a day in the first, second and third trimesters, and breastfeeding about 500."
      ar: "الحمل محتاج حوالي ٧٠ و٢٦٠ و٥٠٠ سعرة زيادة في اليوم في التلت الأول والتاني والتالت، والرضاعة حوالي ٥٠٠."
    supports: conflicts

# nutrition.yaml → ramadan
sources:
  - title: "Ramadan 2026: A time for health"
    org: "WHO Regional Office for the Eastern Mediterranean"
    year: 2026
    url: "https://www.emro.who.int/media/media-events/ramadan-2026.html"
    quote:
      en: "Make iftar and suhoor balanced, delay suhoor as late as practical and drink enough water; people with diabetes should see a doctor before Ramadan."
      ar: "خلّي الفطار والسحور متوازنين، أخّر السحور على قد ما تقدر واشرب مية كفاية؛ واللي عنده سكر يكشف عند دكتور قبل رمضان."
    supports: exact

# nutrition.yaml → cardio_counted
sources:
  - title: "Dietary Reference Values for nutrients: Summary report"
    org: "EFSA"
    year: 2017
    doi: "10.2903/sp.efsa.2017.e15121"
    quote:
      en: "Daily burn is resting burn times the activity level, which counts all the day's physical activity."
      ar: "الحرق اليومي = الحرق وقت الراحة × مستوى النشاط، وده بيحسب كل نشاط اليوم."
    supports: exact

# recovery.yaml → nutrition (protein floor, calories, fibre)
sources:
  - title: "ESPEN guideline: Clinical nutrition in surgery"
    org: "ESPEN (Weimann A et al., Clin Nutr)"
    year: 2017
    doi: "10.1016/j.clnu.2017.02.013"
    quote:
      en: "After surgery, needs can be estimated at 25–30 kcal and 1.5 g of protein per kg of ideal body weight a day."
      ar: "بعد العملية، الاحتياج ممكن يتقدّر بـ ٢٥–٣٠ سعرة و١٫٥ جم بروتين لكل كيلو من الوزن المثالي في اليوم."
    supports: exact          # protein_floor_g_per_kg; "range" for the sitting-day calories
  - title: "Scientific Opinion on Dietary Reference Values for carbohydrates and dietary fibre"
    org: "EFSA NDA Panel"
    year: 2010
    doi: "10.2903/j.efsa.2010.1462"
    quote:
      en: "25 g of fibre a day is enough for normal bowel function in adults."
      ar: "٢٥ جم ألياف في اليوم كفاية عشان الهضم والإخراج يبقوا طبيعيين عند الكبار."
    supports: range          # fibre_min_g 30
  - title: "Carbohydrate intake for adults and children: WHO guideline"
    org: "WHO"
    year: 2023
    url: "https://www.who.int/publications/i/item/9789240073593"
    quote:
      en: "Adults should eat at least 25 g of naturally occurring fibre a day."
      ar: "الكبار المفروض ياكلوا على الأقل ٢٥ جم ألياف طبيعية في اليوم."
    supports: range
```

### 6.3 What "Why this plan" would show

Under each group's existing "Source" line (the book `ref`), a new collapsible **"Checked against"** block (EN) /
**"اتراجع على"** (AR), one row per source:

- a small badge: **Matches** (exact, green) / **Within range** (range, neutral) / **Differs** (conflicts, amber);
- `org` · `year`, and the title as a link (DOI → `https://doi.org/<doi>`, otherwise `url`), opening in a new tab;
- the quote in the user's language, and the `note` if there is one;
- for a **Differs** badge, one extra line saying what the app does instead and why, for example "We use the book's
  1.2–1.6 g/lb because …". Without that line a user would see a contradiction and no explanation, so I'd keep
  `conflicts` entries out of the app until you have decided each one. The research doc keeps them either way.

Rules that are `placeholder: true` but now have an `exact` or `range` source (such as `activity_standard` after a
change, or `recovery.nutrition` protein) would swap the "Not yet from a book" label for **"From published guidelines"**.

Tests to add when this is built: the loader schema (fields, `supports` values, DOI/URL format), "every rule with
`sources` shows them on Why", the EN + AR quote both present, and the e2e no-price/brand check (already covers every
page).
