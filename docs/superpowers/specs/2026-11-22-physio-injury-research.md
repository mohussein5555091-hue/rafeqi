# Physiotherapy-only research for the Recovery mode generic protocol (injuries other than lumbar microdiscectomy)

Status: research notes for the owner to review. Nothing here is built. No repo file other than this one was touched.
Written 2026-11-21 (file dated 2026-11-22 to sit with the recovery-mode spec).
Context: `docs/superpowers/specs/2026-11-22-recovery-mode-design.md` section 5.2 (stages R0-R4, path A clinician-led, path B
no doctor yet, the "generic protocol").

## 0. How to read this file

**Owner's rule applied:** only physiotherapy guidelines. I accepted (a) clinical practice guidelines written and published
by physiotherapy bodies (APTA Academy of Orthopaedic PT / AAOPT + JOSPT, KNGF), (b) physiotherapy department protocols and
leaflets from hospitals (NHS trusts), (c) consensus or guideline papers by physiotherapists in physio-run journals (BESS
allied-health group, J Physiother appraisals). I excluded NHS.uk general pages, surgeon leaflets, fitness sites, private
clinic pages, Physiopedia, and US hospital protocols I did not read.

**Status tags.** `[read]` = I downloaded and read the document (full text or the relevant sections). `[abstract]` = I read
the abstract/summary only. `[snippet]` = seen only in search results, not verified. Anything marked `[mine]` is my own
mapping or synthesis, not something a source says.

**Three borderline sources** (physiotherapist authors, but the paper is a single study or sits in a non-physio journal).
They are in section 1.4 and are used only where flagged `(borderline)`. The owner can strike them. The "pain up to 3-5/10 and
settled by the next morning" model the owner asked about comes from this group, because the JOSPT guidelines themselves give
no numeric rule (see 2.1).

**Most important honest limits**
- No physio-body guideline gives exact days that a user may advance without a clinician. Every source I read is either
  criteria-based or says "time is a guide, a clinician decides". Typical durations are in this file only as expectation
  ranges.
- Several of the 16 injuries have no accessible physio guideline (medial elbow, wrist sprain loading, pectoralis major
  strain non-operative, biceps tendinopathy non-operative, SLAP non-operative). I say so under each rather than fill the gap.
- The CPGs rarely give sets/reps/loads. Where numbers exist they come from NHS physio leaflets and are listed with their
  source.

## 1. Source register

### 1.1 Clinical practice guidelines (physio bodies)

| ID | Organisation | Title | Year | URL | What it says (<= 2 sentences) | Status |
|---|---|---|---|---|---|---|
| J1 | AAOPT / APTA, JOSPT | Interventions for the Management of Acute and Chronic Low Back Pain: Revision 2021 (George et al.) | 2021 | https://www.orthopt.org/uploads/content_files/files/jospt.2021.0304.pdf (PMC copy: https://pmc.ncbi.nlm.nih.gov/articles/PMC10508241) | Physical therapists "can use" exercise incl. trunk muscle activation for acute LBP with leg pain; "should not use mechanical traction" for chronic LBP with leg pain; active education includes "remaining active, pacing". It states red-flag screening is standard but does not list the flags. | [read] |
| J2 | AAOPT / APTA, JOSPT | Neck Pain: Revision 2017 (Blanpied et al.) | 2017 | https://www.orthopt.org/uploads/content_files/files/Neck%20Pain%20CPG%20-%20Revision%202017.pdf | Grade A: assess for serious pathology (infection, cancer, cardiac involvement, arterial insufficiency, upper cervical ligamentous insufficiency, unexplained cranial nerve dysfunction, fracture) and refer. After whiplash-type injury: return to normal non-provocative activity as soon as possible and reassure that recovery is expected "within the first 2 to 3 months". | [read] |
| J3 | AAOPT / APTA + Quebec groups, JOSPT | Rotator Cuff Tendinopathy Diagnosis, Nonsurgical Medical Care, and Rehabilitation: A CPG (Desmeules et al.) | 2025 | https://www.orthopt.org/uploads/content_files/files/Rotator_Cuff_CPG.pdf (DOI 10.2519/jospt.2025.13182) | Grade A: "an active rehabilitation exercise program ... motor control and/or resistance training exercises of various load, as an initial treatment". Refer to a musculoskeletal physician if pain/disability persist after a maximum of 12 weeks of appropriate non-surgical care. | [read] |
| J4 | AAOPT / APTA, JOSPT | Patellofemoral Pain: CPG linked to the ICF (Willy et al.) | 2019 | https://www.orthopt.org/content/s/patellofemoral-pain-2019 (DOI 10.2519/jospt.2019.0302) | Decision tree: hip and quadriceps strengthening (A), foot orthoses (A), taping (B), activity modification/relative rest (F). It uses an irritability stage (high/moderate/low) to match dose to tissue status. | [read] decision tree only; full text [snippet] (could not download it) |
| J5 | AAOPT / APTA, JOSPT | Achilles Pain, Stiffness, and Muscle Power Deficits: Midportion Achilles Tendinopathy Revision 2024 (Chimenti et al.) | 2024 | https://www.orthopt.org/uploads/content_files/files/Achilles_Pain_revision_2024.pdf | "tendon loading exercise, with loads as high as tolerated, as a first-line treatment" (B), at least 3 times a week (E); "complete rest is not indicated ... continue their activities within their pain tolerance" (B). | [read] |
| J6 | AAOPT / APTA, JOSPT | Ankle Stability and Movement Coordination Impairments: Lateral Ankle Ligament Sprains Revision 2021 (Martin et al.) | 2021 | https://www.orthopt.org/uploads/content_files/files/jospt.2021.0302.pdf | Grade A: external support (brace/taping) and "progressively bear weight"; in more severe injuries immobilisation "for up to 10 days post injury"; structured exercise (protected active ROM, neuromuscular, balance). Acute phase is "1 to 2 weeks or less", postacute runs to 12 months; 60% recover by 12 months, 40% develop chronic ankle instability. | [read] |
| J7 | AAOPT + AASPT / APTA, JOSPT | Hamstring Strain Injury in Athletes (Martin et al.) | 2022 | https://www.orthopt.org/uploads/content_files/files/Hamstring_Strain_Injury_in_Athletes.pdf | Grade B: eccentric training to tolerance plus stretching, strengthening, stabilisation and progressive running; progressive agility and trunk stabilisation to cut reinjury. Grade III strains (complete tear, palpable mass, cannot walk) are referred to a physician. | [read] |
| J8 | AAOPT / APTA, JOSPT | Knee Stability and Movement Coordination Impairments: Knee Ligament Sprain Revision 2017 (Logerstedt et al.) | 2017 | https://www.orthopt.org/uploads/content_files/files/Knee%20Ligament%20Sprain%20CPG%20-%202017.pdf | After ACL reconstruction: immediate mobilisation within 1 week (B); weight-bearing and non-weight-bearing concentric and eccentric exercise within 4-6 weeks, 2-3 times a week "for 6 to 10 months" (A); neuromuscular re-education with strengthening (A). | [read] |
| J9 | AAOPT / APTA, JOSPT | Knee Pain and Mobility Impairments: Meniscal and Articular Cartilage Lesions Revision 2018 (Logerstedt et al.) | 2018 | https://www.orthopt.org/uploads/content_files/files/Knee%20pain%20and%20mobility%20impairments%202018.pdf | Supervised progressive ROM, knee and hip strength training and neuromuscular training for meniscus tears and after surgery (B); early progressive weight bearing after meniscal repair (C). Mostly post-surgical. | [read] |
| J10 | AHUEPT + AAOPT / APTA, JOSPT | Lateral Elbow Pain and Muscle Function Impairments (Lucado et al.) | 2022 | https://www.orthopt.org/uploads/content_files/files/lucado_et_al_2022_lateral_elbow_pain_and_muscle_function_impairments.pdf | Grade B: isometric, concentric and/or eccentric resisted wrist-extensor exercise for subacute/chronic lateral elbow tendinopathy; grade F: a phased approach to reintroduce stress. Pain-intensity bands used for irritability: mild 3/10, moderate 4-6/10, severe 7/10. | [read] |
| K1 | KNGF (Royal Dutch Society for Physical Therapy) | Management of low back pain and lumbosacral radicular syndrome: the KNGF guideline (Apeldoorn et al.) | 2024 | https://pmc.ncbi.nlm.nih.gov/articles/PMC11112513 | Patients without red flags go into low/moderate/high risk-of-persistence profiles; "criteria for initiating and discontinuing physical therapy, and referral to a general practitioner are specified". | [abstract] |
| K2 | KNGF | Acute lateral ankle ligament injury guideline | n/a | (KNGF Dutch site; not opened) | Reported to rest on normal healing (inflammation, proliferation, remodelling). | [snippet] |

### 1.2 Physiotherapy department protocols and leaflets (NHS)

| ID | Organisation | Title | Year | URL | What it says | Status |
|---|---|---|---|---|---|---|
| N1 | Royal United Hospitals Bath NHS FT, Physiotherapy | Patellar tendinopathy advice leaflet (ref RUH ABC/567) | 2021 | https://www.ruh.nhs.uk/patients/services/physiotherapy/documents/Patellar_Tendinopathy.pdf | "If the exercises make your knee pain worse the next day you should reduce the number of repetitions, the weight or the speed." Stage 1 isometric wall sit 30 s x 5; stage 2 leg press/extension 4 x 6, 2-3 times a week; "avoid deep squats e.g. squatting beyond 90 degrees"; "It is important not to rest completely." | [read] |
| N2 | Leeds Community Healthcare NHS Trust, MSK physiotherapy | Patella tendinopathy | n/d | https://leedscommunityhealthcare.nhs.uk/our-services-a-z/musculoskeletal-msk/knee-problems/known-diagnosed-knee-problems/patella-tendonopathy | Wall sit at 70 degrees 5 x 30-45 s, 3-5 times a day; progress to bodyweight squat "if the wall sit causes less than 3/10 pain"; split squat, then stiff-leg deadlift, 2-3 sets x 10-15 every other day. | [read] |
| N3 | Swansea Bay University Health Board, Physiotherapy | Patella tendinopathy | n/d | https://sbuhb.nhs.wales/hospitals/a-z-services/physiotherapy/musculoskeletal-physiotherapy/knee-pain/patella-tendinopathy/ | Four stages: isometric (5 x 45 s up to 70% effort), isotonic (3-4 sets, 15RM to 6RM), energy-storing (jump/skip/bound), return to sport. Gate to stage 3: "strength matches the other leg" and pain on load tests returns to baseline within 24 hours. (Page contains internal frequency inconsistencies.) | [read] |
| N4 | NHS Greater Glasgow and Clyde, Physiotherapy (Right Decisions) | Anterior Cruciate Ligament Reconstruction: Guidelines for Rehabilitation | 2019 | https://rightdecisions.scot.nhs.uk/media/tr3l5l44/nhsggc-anterior-cruciate-ligament-reconstruction-rehab-guidelines-january-2019.pdf | Four phases (day 1+, 4-12 wk, 3-6 mo, >6 mo) with measured gates: hop test and strength 80% LSI (limb symmetry index) to enter phase 3, 90% to enter phase 4, 90-100% to finish. | [read] |
| N5 | Royal United Hospitals Bath NHS FT, Physiotherapy | ACL reconstruction physiotherapy guidelines (based on van Grinsven 2010) | 2019 | https://www.ruh.nhs.uk/For_Clinicians/departments_ruh/Physiotherapy/documents/ACL_Physio_Protocol.pdf | Return to sport "at least 6 months" with full movement, quad/hamstring strength >85% and hop test >85% of the other leg; "avoid leg extension with weight for quadriceps until week 8", "avoid weights for the hamstrings until week 9". | [read] |
| N6 | Chelsea and Westminster Hospital NHS FT | ACL reconstruction: the rehabilitation (2024 update) | 2024 | https://www.chelwest.nhs.uk/your-visit/patient-leaflets/aclr-the-rehabilitation-2024.pdf | "The rehabilitation process lasts a minimum of 9-12 months ... average time to return to full pivoting, contact sports is between 12-18 months"; return to sport only after strength, hop, movement analysis, sport drills and ACL-RSI confidence criteria. | [read] |
| N7 | NHS GGC MSK physiotherapy index (Right Decisions) | Anterior - groin - adductor | 2024 (reviewed) | https://www.rightdecisions.scot.nhs.uk/ggc-msk-index/hip/anterior-groin-adductor | Muscle retraining "isometrics -> functional exercise"; adductor strengthening concentric and eccentric (isometrics if very sore); significant improvement "usually takes 3-4 months, and up to 6 months". | [read] |
| N8 | Berkshire Healthcare NHS FT, Physiotherapy | Groin strain (BH1165h) | 2026 | https://www.berkshirehealthcare.nhs.uk/media/w13npqcr/bh1165h-groin-strain-v1-feb-2026.pdf | First 48-72 h POLICE (protection, optimal loading...); gentle exercises (ball squeeze 5 s x 10-20, bridge with squeeze, bottom-leg lift) "may be uncomfortable, but they should not significantly increase your symptoms". | [read] |
| N9 | Sherwood Forest Hospitals / Nottinghamshire ICS, MSK physiotherapy | Meniscal tears (patient information) | 2020 | https://sfh-tr.nhs.uk/media/dt2cnqbl/kmh_000689_msk_meniscal-tears_leaflet-v4ea_a5_2020.pdf | Rest 1-2 days then "get active again as quickly as possible"; most non-surgical patients "do just as well as" surgical ones; surgery if large tear with severe symptoms "including locking and giving way"; small outer-edge tears may take 2-3 months to heal. | [read] |
| N10 | NHS GGC physiotherapy (Right Decisions) | Lateral epicondylalgia (tennis elbow) exercise booklet | n/d | https://rightdecisions.scot.nhs.uk/media/je5g5qzk/tennis-elbow-exercise-booklet.pdf | Eccentric wrist-extensor programme 3 x 15, twice daily, "important to experience some discomfort"; progress with hand weight when current programme "no longer painful". (Conflicts with N11/N12 on discomfort; see 2.1.) | [read] |
| N11 | Berkshire Healthcare NHS FT, Physiotherapy | Lateral elbow tendinopathy (advice page / leaflet) | 2026 | https://www.berkshirehealthcare.nhs.uk/advice/lateral-elbow-tendinopathy | Isometric then eccentric wrist extension, little and often; exercises "should not significantly increase your symptoms"; "80-90% self resolve over 1-2 years". | [read] |
| N12 | Newcastle Hospitals Occupational Health physiotherapy | Tennis elbow staff leaflet | 2024 | https://newcastle-hospitals.nhs.uk/wp-content/uploads/2021/11/2024-Newcastle-OHS-Tennis-Elbow-leaflet_PRINT_ONLY.pdf | "Most episodes ... will resolve within six weeks if the correct advice ... followed"; modify gripping, lifting, twisting. | [read] first part |
| N13 | Newcastle Hospitals Occupational Health physiotherapy | Wrist pain staff leaflet | 2024 | https://newcastle-hospitals.nhs.uk/wp-content/uploads/2023/02/2024-Newcastle-OHS-Wrist-Pain-Leaflet_PRINT_ONLY.pdf | Rest 24-72 h but keep gentle movement; exercises 5-10 reps x 3 a day; "You do not have to be pain free to return to or remain at work". Go to A and E if you suspect a fracture/dislocation, there was a snap/pop, the wrist changed shape, or you cannot move/hold. | [read] |
| N14 | Royal Berkshire NHS FT, Orthopaedic Physiotherapy | Pectoralis major tendon repair: advice and exercises | 2026 | https://www.royalberkshire.nhs.uk/media/fqte1v04/pectoralis-major-tendon-repair_jun26.pdf | Sling ~3 weeks; no forced stretching; 3+ months begin strengthening the repaired pec; "When performing bench press or pectoral flys, do not let the elbow drop below the level of the shoulder. Avoid high weights with low reps." (Post-surgical.) | [read] |
| N15 | Royal Berkshire NHS FT, Orthopaedic Physiotherapy | Distal biceps tendon repair: advice and exercises | 2026 | https://www.royalberkshire.nhs.uk/media/ctukxdzk/distal-biceps-tendon-repair_jun26.pdf | "Do not complete any forced elbow straightening, resisted elbow bending or resisted forearm twisting for 6 weeks"; heavy lifting 3+ months; contact sport 3-6 months. (Post-surgical.) | [read] |
| N16 | Robert Jones and Agnes Hunt Orthopaedic Hospital NHS FT, Advanced Physiotherapy Practitioners | Rehabilitation guide following arthroscopic SLAP repair | 2024 | https://www.rjah.nhs.uk/media/4aelo3fr/arthroscopic-slap-repair-guideline-2024.pdf | "Avoid loaded/resisted elbow flexion 6/52"; avoid end-range external rotation or abduction + external rotation for the first 12 weeks; light lifting after 6 weeks, heavy lifting after 3 months, contact sport 3-6 months. (Post-surgical.) | [read] |
| N17 | Gloucestershire Hospitals NHS FT, Emergency Department | Neck pain (GHPI0913) | 2024 | https://www.gloshospitals.nhs.uk/documents/21328/Neck_pain_GHPI0913_07_24.pdf | "Staying still for too long is unhelpful and can delay recovery"; pain peaks in the first 24-36 hours then eases over weeks. (ED leaflet, physio authorship not confirmed: use only as a weak cross-check.) | [read] partly |

### 1.3 Physiotherapist-authored consensus / guideline papers

| ID | Organisation | Title | Year | URL | What it says | Status |
|---|---|---|---|---|---|---|
| B1 | British Elbow and Shoulder Society (BESS) allied-health guideline group (110 of 138 respondents were physiotherapists) | Current UK rehabilitation practice after arthroscopic stabilisation for recurrent traumatic shoulder instability (Maher et al., Shoulder & Elbow) | 2023/24 | https://pmc.ncbi.nlm.nih.gov/articles/PMC10902418 | UK practice: sling up to 4-6 weeks, active movement most often from 6 weeks, manual work 12 weeks, contact sport 12-16 weeks; authors conclude "time-based markers ... dominate" and "no clear consensus". Survey, not a guideline. | [read] |
| B2 | BESS | Guideline for traumatic anterior shoulder instability, non-operative and after Bankart repair (Wong, Jaggi, Kearney, Gwilym, Shoulder & Elbow) | 2026 | DOI 10.1177/17585732261439731 (found via https://ora.ox.ac.uk/objects/uuid:58f0ff88-59f6-403c-9c24-468aed573362) | Five phases (acute protection 0-3 wk, movement and early strengthening 3-6 wk, progressive strengthening 6-12 wk, return to sport >12 wk, high-level function), "criteria-based progression to contact sport". | [snippet] |

### 1.4 Borderline: physiotherapist authors, but not a guideline or not a physio journal (owner decides)

| ID | Source | Year | What it says | Status |
|---|---|---|---|---|
| S1 | Silbernagel KG, Thomee R, Eriksson BI, Karlsson J. "Continued sports activity, using a pain-monitoring model, during rehabilitation in patients with Achilles tendinopathy: a randomized controlled study." Am J Sports Med. https://pubmed.ncbi.nlm.nih.gov/17307888/ | 2007 | RCT: continued running/jumping under a pain-monitoring model had "no negative effects". Cited by the JOSPT Achilles CPG (J5). Numbers as reported by a secondary review: pain "not allowed to reach level 5" on a 0-10 scale during activity; after exercise it "should have subsided by the following morning". | abstract [read]; numbers [snippet] |
| T1 | Thorborg K (PT). "Current Clinical Concepts: Exercise and Load Management of Adductor Strains, Adductor Ruptures, and Long-Standing Adductor-Related Groin Pain." J Athl Train 2023;58(7-8):589-601. https://pmc.ncbi.nlm.nih.gov/articles/PMC10569248/ | 2023 | Phases; high irritability: hold strengthening until the squeeze test is below 5/10 "ideally with pain at 0-2/10"; low irritability: "pain of 3 to 5/10 is acceptable if pain does not persist or worsen notably afterward"; strength about 80-90% before return to sport. (Journal is athletic training, single physio author.) | [read] |
| G1 | Grindem H, Snyder-Mackler L, Moksnes H, Engebretsen L, Risberg MA. "Simple decision rules can reduce reinjury risk by 84% after ACL reconstruction: the Delaware-Oslo ACL cohort study." Br J Sports Med 2016. https://pmc.ncbi.nlm.nih.gov/articles/PMC4912389 | 2016 | Cohort (3 of 5 authors physios): reinjury fell 51% for each month return to sport was delayed until 9 months; passing criteria (>90% on strength and hop tests) cut reinjury (38.2% failed vs 5.6% passed). | abstract [read] |
| T2 | Thomee R. "A comprehensive treatment approach for patellofemoral pain syndrome in young women." Phys Ther 1997. https://pubmed.ncbi.nlm.nih.gov/9413448/ | 1997 | Physio journal, 12-week programme with a "pain monitoring system" and gradually progressing training; isometric and eccentric training gave similar results; 85% sport pain-free at 12 months. | abstract [read] |

### 1.5 Candidate sources I saw but did not read (not used)
- MGH / HSS physical therapy protocols (pec major repair, SLAP type II, non-operative hamstring, non-operative biceps tendonitis). They are hospital physio-department protocols and would qualify if the owner accepts US hospitals. Not read.
- Other AAOPT CPGs on the orthopt.org list that cover gym-relevant injuries not in the owner's list: Nonarthritic hip joint pain / femoroacetabular impingement (2023), Heel pain / plantar fasciitis (2023), Carpal tunnel (2019), Distal radius fracture rehabilitation, Shoulder adhesive capsulitis (2013), Exercise-based knee and ACL injury prevention (2023). Titles only [snippet].

## 2. Principles that recur across the physio sources (useful for the generic protocol)

### 2.1 Pain and load rules
1. **No complete rest.** J5: "complete rest is not indicated". N1: "It is important not to rest completely." J6: "progressively bear weight", protected active ROM. J8: immediate mobilisation after ACL reconstruction. J2: neck pain: return to normal non-provocative activity early. N9: "get active again as quickly as possible". So the spec's R0 "paused" should mean "protected and loaded within tolerance", not zero loading. [mine: this affects the spec]
2. **Numbers for the pain gate are not in the CPGs.** The only numerics from physio sources I read:
   - Silbernagel pain-monitoring model (S1, borderline): during activity below 5/10; after exercise may reach 5/10 but settled by the next morning; no week-on-week increase in pain/stiffness. [snippet for numbers]
   - Leeds Community Healthcare (N2): progress a step only if the previous step causes "less than 3/10 pain".
   - RUH Bath (N1): next-day worsening means reduce repetitions, weight or speed.
   - Thorborg (T1, borderline): high irritability needs 0-2/10 before heavy strengthening; low irritability tolerates 3-5/10 if it does not persist or worsen.
   - JOSPT lateral elbow (J10): irritability bands mild 3/10, moderate 4-6/10, severe 7/10 (a classification, not a stop rule).
   - So the owner's "pain <= 3-5/10 during, back to baseline by the next morning" is consistent with S1, N1, N2 and T1. It is not stated by any JOSPT CPG. Rafeqi can cite N1/N2 for the rule and S1/T1 as borderline.
3. **Not all leaflets agree.** N10 (older Glasgow booklet) says discomfort is expected during eccentric elbow work; J10 does not endorse it and N8/N11 say exercises "should not significantly increase your symptoms". Use the stricter rule.
4. **Irritability guides dose.** J4 and J10 explicitly match intensity/volume to irritability (high/moderate/low) rather than to the calendar.
5. **Time is not a gate.** N4 and N6 are criteria-based; B1 found UK practice mostly time-based but "no clear consensus"; J6 and J7 give healing-phase durations only as context.
6. **Heal phases (for expectation text only):** hamstring inflammation about 3-5 days, proliferation up to several weeks, remodelling up to 2 years (J7); lateral ankle sprain acute 1-2 weeks, postacute up to 12 months (J6).

### 2.2 What stays with the physio in every guideline (never automate)
Diagnosis and classification; imaging decisions; injections and medicines; manual therapy and mobilisation/manipulation; dry needling; choosing bracing or taping and the level of immobilisation (J6: up to 10 days for severe ankle sprain); sling use and weaning (N14, N15, N16); wound care; strength testing with dynamometers and hop-test batteries (J7, J8, N4); psychological readiness for sport (ACL-RSI in N4, N6); the decision to refer on or to operate (J3: after 12 weeks; J7: Grade III to a physician); and the return-to-sport clearance itself.

## 3. Per-injury notes

Conventions. "Gate" = a criterion to move to the next phase. "[mine]" = my mapping to Rafeqi vocabulary (`data/vocab/movements.yaml`; spine tags `spinalFlexionLoaded` etc. are the planned `spine_loads` of the recovery slice).
Rafeqi vocabulary note: existing restriction tags are `noOverhead`, `limitRange` (excludes full + overhead range of the injured joint), `noImpact` (excludes jump + locomotion), `noHeavyLoad` (load_factor 0.7). Patterns used below are the app's (`squat`, `hinge`, `kneeExtension`, `kneeFlexion`, `jump`, `locomotion`, `shoulderExternalRotation`, `elbowFlexion` etc.). Gaps in the vocabulary are collected in section 5.

---
### 3.1 Low back pain / lumbar disc herniation with sciatica (non-surgical)
Sources: J1 [read], K1 [abstract]. The lumbar microdiscectomy protocol is already in the spec; this is the non-surgical case.

- **Phases:** J1 does not define timed phases. It splits by duration (acute, subacute, chronic) and by leg pain. K1 splits patients by risk of persistent symptoms (low/moderate/high) and specifies "criteria for initiating and discontinuing physical therapy, and referral to a general practitioner" (K1 full text not read: criteria unknown). Typical timing from J1/K1: none quotable. [no source for days]
- **Allowed:** stay active with pacing (J1); acute LBP with leg pain: "may use" trunk strengthening, endurance and trunk-muscle activation exercise; chronic: multimodal, aerobic, aquatic and general exercise (J1, grade A for chronic); general exercise after lumbar surgery (J1, C). Neural mobilisation "may" be used for chronic leg pain (J1) [clinician-delivered].
- **Not recommended:** mechanical traction for chronic LBP with leg pain (J1 "should not").
- **Avoid/modify:** J1 gives no movement-level restrictions for loading (no "avoid flexion" statements found). So the spine-tag restrictions (`spinalFlexionLoaded`, `axialLoad`...) for non-surgical sciatica have **no physio-guideline support** that I could read. [gap]
- **Red flags:** J1 says clinicians must screen for red flags but does not list them (the list sits in other guidelines). K1 excludes red flags and alarm symptoms by design. I could not confirm a physio-authored list of cauda equina features; trust leaflets that list them (numbness around buttocks/inner thighs, new bladder or bowel change) appeared only as snippets and I could not confirm physio authorship. The spec's emergency list should keep its own cited source.
- **Stays with physio:** classification, traction/manual therapy, neural mobilisation, the decision to refer back to a GP (K1).
- **Rafeqi mapping [mine]:** walking, general aerobic, bodyweight trunk activation (`core`, `breathing`, `walking`, `cycling`) are supported as "allowed"; any lifting restriction is not supported by what I read.

---
### 3.2 Rotator cuff related shoulder pain / subacromial pain / tendinopathy
Sources: J3 [read].
- **Phases:** J3 gives no stages. Course: initial active rehabilitation; imaging only if no improvement within 12 weeks; refer after a maximum of 12 weeks of appropriate non-surgical care if pain/disability persist (rec. 10, 14).
- **Allowed:** active rehabilitation "which may include motor control and/or resistance training exercises of various load" as initial treatment (A). The CPG says evidence is unclear whether higher-load beats lower-load and whether supervised beats home-based; "more research is needed about optimal dosage". No sets/reps/loads given.
- **Not recommended:** therapeutic ultrasound (B/C), ESWT for non-calcific tendinopathy (C); subacromial decompression surgery is not recommended (from the companion 2022 RTW CPG, snippet).
- **Avoid/modify:** J3 states no movement-level restrictions (no "avoid overhead"). Activity modification is part of patient education (C). [gap]
- **Gates / return to sport:** consider capacity and load tolerance of the cuff and related muscles (F); use validated patient-rated outcomes plus functional performance measures (F). No numeric gate.
- **Red flags:** "suspicious deformity, fever and/or chills, signs or symptoms suggesting cardiovascular or visceral impairment, and history or suspicion of cancer" (rec. 3, grade F). Persistent severe pain/disability after 12 weeks: referral.
- **Stays with physio/medical:** imaging choice, injections, medicines, referral.
- **Rafeqi mapping [mine]:** pain-guided resistance (`shoulderExternalRotation`, `horizontalPull`, `verticalPull` within tolerance); the user's own painful-movement chips (`overheadPress`, `lateralRaise`, `noOverhead`) already express the only restrictions the guideline implies.

---
### 3.3 Shoulder instability / labral (SLAP)
Sources: B1 [read], B2 [snippet], N16 [read] (post-operative SLAP repair). **No physio guideline for non-operative SLAP, and none for non-operative anterior instability beyond B2 [snippet] was readable.**
- **Phases (anterior instability, B2 snippet):** 0-3 wk protection and education; 3-6 wk movement and early strengthening; 6-12 wk progressive strengthening; >12 wk return to sport; then high-level function; "criteria-based progression to contact sport". B1 (survey, read): after stabilisation surgery, sling most often up to 4-6 weeks, active movement from 6 weeks, manual work 12 weeks, contact sport 12-16 weeks, psychological readiness the most used criterion.
- **After SLAP repair (N16):** sling wean over 3 weeks; active-assisted ROM from week 1 "no restrictions in range but do not overstretch"; avoid loaded elbow flexion 6 weeks; avoid end-range external rotation and abduction/external rotation for 12 weeks; light lifting after 6 weeks, heavy lifting after 3 months; progressive resisted biceps from the 6-12 week block; throwing/plyometrics only after 12 weeks; contact sport 3-6 months. Gates it lists: full active ROM by 6 weeks, normal movement pattern by 12 weeks, Y-balance test, posterior shoulder endurance test, "ability to perform unilateral shoulder press" at >12 weeks.
- **Avoid/modify [mine from N16/leaflets]:** `shoulderExternalRotation` and `overhead` range at end range; `shoulderAbduction` with external rotation; resisted `elbowFlexion` (biceps anchor) for 6 weeks after SLAP repair. Non-operative: no source read.
- **Red flags:** recurrent dislocation, new neurological signs: not stated in a physio source I could read. [gap]
- **Stays with physio:** sling, reduction, ROM limits, return-to-contact decisions, force-plate or psychological readiness testing.

---
### 3.4 Patellofemoral pain
Sources: J4 [decision tree read; full text not accessed], T2 (borderline abstract). The Dutch multidisciplinary anterior knee pain guideline was commissioned by the sports medicine association and was **excluded** under the owner's rule.
- **Phases:** J4 defines an irritability stage (high/moderate/low) rather than phases. Time: no quotable duration from physio sources I read; T2 used a 12-week programme.
- **Allowed:** hip/gluteal strengthening (A), quadriceps strengthening (A), foot orthoses (A), taping (B) as an add-on, activity modification/relative rest (F), gait and movement retraining (C), muscle stretching for tight structures (F). Press-style squats/step-downs are the usual loading tests (J4 uses the lateral step-down test).
- **Avoid/modify:** J4 lists "reproduction of retropatellar or peripatellar pain during squatting" as the key diagnostic sign (snippet), implying painful squatting range is the aggravator. No numeric depth limit in what I read. [gap]
- **Gate:** J4 decision tree re-evaluates and matches dose to irritability. T2: pain monitoring plus gradual progression.
- **Red flags:** J4 states clinicians should recognise signs of serious pathological knee conditions and refer, without listing them in the decision tree I read.
- **Rafeqi mapping [mine]:** `squat`/`lunge`/`kneeExtension` loaded within pain-free range; `limitRange` on the knee as the user's lever; `hipAbduction` and `hinge` (glute work) encouraged.

---
### 3.5 Patellar tendinopathy
Sources: N1, N2, N3 [read]; J5 for the general tendon-loading principle [read].
- **Phases (N3):** 1 isometric; 2 isotonic; 3 energy-storing (jump, bound, skip); 4 return to sport. N1 uses the same logic: stage 1 if pain is moderate/severe "on simple activities such as walking or ... stairs"; stage 2 if mild and mainly with running/jumping.
- **Dose:**
  - Isometric: N1 wall sit 30 s x 5; N2 wall sit at 70 degrees 5 x 30-45 s, 3-5 times a day, 1-2 min rest; N3 5 x 45 s, 2-3 times a day, up to 70% effort.
  - Isotonic: N1 leg press/extension 4 sets x 6 reps, 2-3 times a week, start slow, add weight then speed; single-leg target 1-1.5 x body weight for high-impact sport. N2 2-3 sets x 10-15, every other day. N3 3-4 sets, 15RM progressing to 6RM.
  - Energy storage: N3 build volume then intensity of jumping/bounding/skipping from low height.
- **Gates:** N2 less than 3/10 pain on the current step before the next. N1 no next-day flare. N3: stage 3 needs strength matching the other leg and pain on load tests back to baseline within 24 h; stage 4 needs tolerance of full training.
- **Avoid/modify:** N1: avoid stretching the tendon; avoid deep squats beyond 90 degrees; avoid jumping, hopping, sprinting depending on pain; keep other exercise (swimming, cycling, cross-trainer); avoid steroid injection around the tendon (clinician decision). N1 names too many squats, too deep or too heavy as a cause.
- **Typical timing:** none given in these three. (A fourth leaflet said 6-9 months but looked unreliable and is excluded.)
- **Red flags:** none listed in N1-N3. J3-type referral after persistent symptoms is a clinician decision.
- **Rafeqi mapping [mine]:** `kneeExtension` and `squat` in `partial` range; `limitRange` + `noImpact` while stages 1-2; the `jump` pattern returns in stage 3; `stretch` of the quad excluded.

---
### 3.6 ACL injury (non-operative and after reconstruction)
Sources: J8, N4, N5, N6 [read]; G1 (borderline).
**Non-operative ACL:** J8 gives no non-operative rehabilitation protocol I could read (bracing "may" be used for ACL deficiency, C; neuromuscular re-education with strengthening, A). No staged non-operative physio protocol found. [gap] **After reconstruction** (path A):
- **Phases (N4):** 1 day 1+: protect, terminal extension, gait, quad activation, mini squats 0-50 degrees, static bike; 2 about 4-12 weeks: strength, full ROM, return-to-running programme and basic agility with no pivoting, early plyometrics; 3 about 3-6 months: running, jumping, hopping; 4 beyond 6 months: sport-specific.
- **Gates (N4):** phase 1 to 2: terminal extension, normal gait unaided, no worsening effusion. Phase 2 to 3: full flexion and extension, pain-free and effusion-controlled running programme, single hop and strength (leg press/single-leg sit-to-stand) and single-leg bridge 80% LSI. Phase 3 to 4: pain- and effusion-free continuous running, hop battery and strength 90% LSI. Finish: 90-100% LSI, ACL-RSI where indicated. Also Y-balance anterior reach difference under 4 cm for sport (N4 appendix).
- **Gates (N5):** phase 2 (weeks 2-9) needs pain equal to or below the previous week, full extension and 90 degrees flexion, mini squats 0-30 degrees; phase 3 (week 9-16) needs full ROM and normal gait; phase 4 (week 16+) needs quad/hamstring >75% and hop >75%; return to sport at least 6 months with >85% strength and hop test. Early restrictions: leg extension with weight not before week 8; hamstring weights not before week 9; no breaststroke kick before 12 weeks; "act promptly in cases of persisting pain, inflammation or limited ROM as there is a risk of developing arthrofibrosis".
- **Timing:** J8 exercise 2-3 times a week "for 6 to 10 months"; N6: rehab minimum 9-12 months, pivoting/contact sport 12-18 months (up to 2 years); G1 (borderline): later than 9 months and >90% symmetry lowers reinjury.
- **Exercise types:** J8: weight-bearing and non-weight-bearing concentric and eccentric within 4-6 weeks; NMES 6-8 weeks (A); cryotherapy early (B). N4: return-to-running walk/jog table; "signs of too rapid progression: increased pain, increased swelling, decreased range of movement".
- **Avoid/modify [mine]:** `kneeExtension` open-chain loaded (before week 8 in N5, graft-dependent), loaded `kneeFlexion` (before week 9, hamstring graft), `jump`, `locomotion` run (until phase 2 gates), pivoting/cutting (no vocab tag). Phase gates need hop and strength tests that Rafeqi cannot measure at home, so they must be clinician-confirmed (path A) and cannot be auto-checked in path B.
- **Red flags:** persistent or rising pain, swelling or loss of ROM (N5: arthrofibrosis risk); J8: suspect serious pathology when symptoms do not match or do not resolve with rehab; wound infection signs (not read here).
- **Stays with physio/surgeon:** graft-specific restrictions, bracing, NMES, all hop/strength testing, ACL-RSI, return-to-sport clearance.

---
### 3.7 Meniscus injury
Sources: J9 [read], N9 [read]. The Royal Berkshire non-operative leaflet link returned 404 and was not read.
- **Phases:** none defined for non-surgical tears. N9: PRICE for 1-2 days, then "get active again as quickly as possible"; a small outer-edge tear may heal in 2-3 months.
- **Allowed:** supervised progressive ROM, knee and hip strengthening and neuromuscular training (J9, B). N9 early exercises: knee flexion with the good foot assisting (hold 5 s x 10, 2-3 sets), straight leg raise 20 cm hold 5 s x 10, bridge. After repair: early progressive weight bearing "may" be considered (C); early progressive return to activity may be considered (C).
- **Avoid/modify:** none stated in J9 or N9 as read. Common advice (avoid deep flexion under load and twisting) is **not supported by these two sources**; I could not find it in a physio guideline. [gap]
- **Red flags / surgery trigger:** N9: locking (knee stuck bent) and "giving way" with a large tear and severe symptoms prompt surgical review; not framed as an emergency.
- **Stays with physio/surgeon:** diagnosis (MRI), repair vs resection, post-repair weight-bearing limits.
- **Rafeqi mapping [mine]:** pain-free `squat`/`lunge` ranges with `limitRange` as the user's lever; no source for a default restriction.

---
### 3.8 Hamstring strain
Sources: J7 [read].
- **Phases:** J7 gives healing biology (inflammation about 3-5 days, proliferation up to several weeks, remodelling up to 2 years) and a progression sequence from Hickey et al. quoted in the CPG: pain-free walking, pain-free normal jogging, running at 70% of perceived maximum speed, pain-free change of direction, pain-free 100% running speed.
- **Allowed:** early hip and knee ROM may reduce scar disorganisation and reinjury (J7 summary of healing). Eccentric training "to the patient's tolerance" (B), added to stretching, strengthening, stabilisation and progressive running; progressive agility and trunk stabilisation (B); neural tissue mobilisation (F); Nordic hamstring exercise in prevention (A). Dose quoted from the CPG's evidence section: eccentric programmes "6 to 12 repetitions, depending on the intensity", load and ROM increased as tolerated, 2-3 times per week.
- **Gates / time to return:** J7 says use hamstring strength, pain at time of injury, days from injury to pain-free walking, and the area of tenderness to estimate time to return to play (B); caution if the athlete did not complete a progressed program including eccentric training (B). It gives no fixed percentage, but warns of high recurrence (13.9-63.3%).
- **Avoid/modify:** potential harm "if the load of the activity is beyond the individual's tolerance"; early on, avoid high-speed running and end-range lengthened loading. Overstretch mechanism: hip flexion with knee extension (reaching, kicking). [mine: maps to `hinge` and `stretch`, `kneeFlexion` eccentric, `locomotion` sprint, `jump`]
- **Red flags:** Grade III (complete tear, diffuse swelling, possible palpable mass, extreme difficulty walking) is referred to a physician. Active knee extension deficit 26-35 degrees is a severe-grade indicator.
- **Stays with physio:** grading, strength/length measurement, running-progression decisions.
- **Rafeqi mapping [mine]:** `kneeFlexion` (curls, then Nordic as eccentric), `hinge` light then progressive, `locomotion` via a staged jog sequence; `stretch` of hamstrings only in tolerable range.

---
### 3.9 Groin / adductor strain
Sources: N7, N8 [read]; T1 (borderline, read). **No JOSPT/APTA CPG on groin strain was found.**
- **Phases:** N8: first 48-72 h POLICE (optimal loading) then gentle ball squeeze/bridge/side-lying leg lift, 10-20 reps, twice daily. N7: isometrics to functional exercise; improvement "3-4 months, and up to 6 months". T1 (borderline): acute/subacute (protect, isometric with little or no pain), conditioning (slow concentric, isometric, eccentric), sport-specific (heavier, plyometrics); return to participation then return to sport; most adductor longus injuries resolve in 1-3 weeks, over 6 weeks counts as long-standing (6-9 months).
- **Dose (T1 borderline):** isometric squeezes 10-30 s; conditioning light loads (15 RM or more) to moderate (12-15 RM); sport-specific 8-10 RM; every other day; Copenhagen adduction exercise progressed by volume.
- **Gates (T1 borderline):** high irritability: wait until the 5-second squeeze is below 5/10, ideally 0-2/10; low irritability: 3-5/10 acceptable if it does not worsen; before return to sport, strength about 80-90% of normal, pain-free including the following 24-48 hours, full training for 1-3 weeks before matches.
- **Avoid/modify:** N7: stretching only if muscle length tests show shortness; reduce load including running and sport so that 24-hour symptoms do not flare. [mine: maps to no tag for adduction; `hipAbduction` is the opposite; `lunge` lateral, `locomotion` cutting have no tag]
- **Red flags:** none in N7/N8 beyond "if making symptoms worse, take a break and speak to your GP"; N7 escalates to orthopaedics only after failed progress (up to 3 treatments).
- **Stays with physio:** diagnosis of adductor vs pubic bone/hip origin; imaging; referral.

---
### 3.10 Lateral elbow tendinopathy (tennis elbow) and medial elbow
Sources: J10, N10, N11, N12 [read]. **Medial elbow (golfer's elbow): no physio guideline found.** Leave out; use the lateral advice only as an analogy flagged as such.
- **Phases:** J10 supports a phased approach (F) and resisted wrist-extensor exercise (B) in subacute/chronic cases; irritability and symptom intensity guide management. Typical: N12 most settle within about 6 weeks with advice; N11 "80-90% self resolve over 1-2 years".
- **Allowed:** isometric first, then eccentric/concentric (J10, N11); N10 eccentric 3 x 15 twice daily (older booklet, accepts discomfort); progress when current exercises "no longer painful" (N10). Add shoulder/scapular stabiliser work when impairments are found (C).
- **Avoid/modify:** N11: avoid repetitive gripping or twisting (door handles, jars); N12: avoid lifting, gripping or twisting, palms up when lifting, regular breaks, larger-grip tools; J10: orthoses are optional (F). [mine: `elbowFlexion` curls with straps, `horizontalPull`/`verticalPull` grip-limited, no wrist-extensor/grip tag]
- **Gates:** pain-free grip strength and maximum grip strength tracked (J10, B); no numeric rule. Irritability: mild 3/10, moderate 4-6/10, severe 7/10 (J10).
- **Red flags:** not stated in the documents read; neck/shoulder referral is mentioned as an adjunct, not as a red flag.
- **Stays with physio:** manual therapy, dry needling, taping, injections.

---
### 3.11 Wrist pain / sprain
Sources: N13 [read]. **No JOSPT CPG for wrist sprain exists in the AAOPT list; the carpal tunnel CPG is a different condition.**
- **Phases:** none. N13: rest 24-72 h with gentle movement, exercises 5-10 reps three times a day, keep working ("You do not have to be pain free to return to or remain at work"); splints for specific tasks only, not continuously, to avoid stiffness and weakness.
- **Avoid/modify:** activity modification (opening tins, painting, heavy lifting). No guidance on push-ups, front rack or loaded wrist extension in any physio source read. [gap] [mine: map to `horizontalPush` full range and `dip`, `bodyweight` plank with the `wrist` joint; use `limitRange` and `noHeavyLoad` with a user-led approach]
- **Red flags (N13):** go to A and E for: severe pain, new trauma, suspected fracture or dislocation, a snap/grinding/pop at injury, a changed shape or colour, being unable to move or hold things, sudden hot swollen joint. See a doctor/physio for tingling, loss of sensation or weakness, worsening or recurring pain, morning stiffness over 30 minutes, lumps.
- **Stays with physio:** exclusion of fracture/ligament injury, splints, return to loaded wrist work.

---
### 3.12 Ankle sprain (lateral)
Sources: J6 [read], K2 [snippet].
- **Phases (J6):** acute 1-2 weeks or less; postacute up to 12 months. Acute: external support (brace/tape), progressive weight bearing, protected active ROM; severe cases semi-rigid brace to below-knee cast "for up to 10 days". Postacute: stretching, neuromuscular training, postural re-education, balance training, return-to-work schedule, brace early.
- **Gates (J6):** no hard thresholds. Measure swelling, ROM (weight-bearing lunge test), single-limb balance, Star Excursion Balance Test, timed single-limb hopping over the episode (A/B). Asymmetry in weight-bearing lunge dorsiflexion greater than 2.5 cm between sides was predictive of sprain risk.
- **Outcome:** 60% recover by 12 months, 40% develop chronic ankle instability; prophylactic bracing and balance training reduce reinjury (A).
- **Avoid/modify:** no movement list; sport-related training with brace early. [mine: `jump`, `locomotion` cutting, `plantarFlexion` loaded; single-leg `squat`/`lunge`]
- **Red flags:** use Ottawa or Bernese ankle rules to decide whether an X-ray is needed to exclude a fracture (J6). Persistent pain/instability beyond a year, or symptoms not matching a simple sprain, point to coexisting injuries (syndesmosis, osteochondral, subtalar).
- **Stays with physio:** diagnosis (drawer tests), bracing/taping choice, manual therapy, dry needling.

---
### 3.13 Achilles tendinopathy
Sources: J5 [read], S1 (borderline).
- **Phases:** J5: "tendon loading" covers eccentric, concentric, isometric, isotonic and plyometric work, progressed by pain tolerance and function. Success at 6-12 months defined by VISA-A above 80 among other criteria.
- **Dose:** "at least 3 times a week at an intensity as high as tolerated" (E); 2018 version said at least twice weekly "within their pain tolerance". Radovanovic trial in the CPG: high-load isometric, 4 days a week, 5 sets of 4 reps at 90% of maximum, neutral ankle. J5 says eccentric is not clearly better than other loading.
- **Pain rule:** "continue their activities within their pain tolerance" (B); S1 (borderline) gives the pain-monitoring numbers (during below 5/10, settled by next morning).
- **Avoid/modify:** heel lifts may be used temporarily to reduce dorsiflexion (C); no low-level laser; no stand-alone ultrasound. Fluoroquinolone antibiotics as a risk factor (cited in the CPG; for a clinician).
- **Red flags:** imaging if the diagnosis is uncertain, response is delayed, or invasive treatment is considered; partial rupture on imaging. [rupture signs not listed in what I read]
- **Rafeqi mapping [mine]:** `plantarFlexion` loaded (slow calf raises), `jump` progressed last, `locomotion` run by tolerance; `stretch` of calf is allowed but not the treatment.

---
### 3.14 Neck pain
Sources: J2 [read]; N17 [read, weak].
- **Phases (J2):** acute, subacute, chronic by duration, and by type (mobility deficit, movement coordination incl. whiplash, headache, radiating pain).
- **Allowed:** acute mobility deficit: neck ROM exercise plus scapulothoracic and upper limb strengthening (B); subacute: neck and shoulder girdle endurance exercise (B); chronic: mixed exercise (strengthening, endurance, aerobic, neuromuscular) (B). After whiplash: return to normal non-provocative activity, minimise cervical collar use, postural and mobility exercises; reassure that recovery is expected within 2-3 months (B).
- **Avoid/modify:** none given as movement restrictions. [mine: `neck` joint load via `shoulderElevation` (shrugs), overhead `verticalPress`, axial load]
- **Red flags (J2, grade A):** infection, cancer, cardiac involvement, arterial insufficiency, upper cervical ligamentous insufficiency, unexplained cranial nerve dysfunction, fracture; cervical myelopathy is described as a progressive condition that needs referral. Radiating pain with neurological signs (Spurling's, distraction) is examined by the clinician. NHS leaflets say new difficulty walking, loss of feeling in arms/legs and difficulty swallowing need urgent help [snippet, authorship not confirmed].
- **Stays with physio:** all manipulation/mobilisation, traction, collar use, dry needling.

---
### 3.15 Pectoralis major strain / tear
Sources: N14 [read] (post-surgical repair). **No physio guideline for non-operative pec major strain was found.** Leave non-operative out.
- **After repair (path A):** sling ~3 weeks; 0-3 weeks wrist/hand/elbow only; 3-6 weeks gentle assisted shoulder motion, "avoid putting your hand behind your back and limit 'out to the side' arm movements", no forced stretching; 6+ weeks mobility and strengthening of other shoulder muscles; 3+ months begin strengthening the repaired pec and sport-specific rehabilitation. X-ray review at about 6 weeks.
- **Avoid/modify:** bench press and flys: do not let the elbow drop below shoulder level; avoid high weights with low reps; warm up slowly. [mine: `horizontalPush` `partial` range only, `dip` excluded, `limitRange`, `noHeavyLoad`; a heavy-load-low-rep tag does not exist]
- **Red flags:** wound changes (weeping, pus, fever) contact GP (N14).
- **Stays with physio/surgeon:** sling use, ROM limits, when to load the repair.

---
### 3.16 Biceps tendinopathy / distal biceps
Sources: N15, N16 [read] (post-surgical). **No physio guideline for non-operative biceps tendinopathy was found.**
- **Distal biceps repair (N15):** sling 1-2 weeks; physio starts 2 weeks after surgery; "Do not complete any forced elbow straightening, resisted elbow bending or resisted forearm twisting for 6 weeks"; driving 3-4 weeks; swimming breaststroke 6-8 weeks, freestyle 3 months; heavy lifting 3+ months; contact sports 3-6 months; surgeon review with X-ray at 6 weeks.
- **Proximal (SLAP repair, N16):** avoid loaded/resisted elbow flexion 6 weeks; progressive biceps resistance from the 6-12 week block.
- **Avoid/modify [mine]:** `elbowFlexion` (curls), `verticalPull`/`horizontalPull` heavy, forearm supination loading; no forearm tag.
- **Red flags:** wound infection signs; numbness after surgery common and temporary but new weakness needs review (N15).
- **Stays with physio/surgeon:** all load progression after repair.

---
### 3.17 Other injuries the guidelines treat as common (not in the owner's list)
Titles only, not read: nonarthritic hip pain/FAI (JOSPT 2023), plantar heel pain (JOSPT 2023), carpal tunnel (2019), distal radius fracture rehab, adhesive capsulitis (2013), exercise-based knee/ACL injury prevention (2023). If the owner wants any of these, they need a second research pass.

## 4. Generic protocol and what the physio sources imply for the spec

### 4.1 Summary table per injury

| Injury | Phases found in physio sources | Typical timing (source) | Key gate | Key restrictions |
|---|---|---|---|---|
| Low back / sciatica non-op | none; duration + leg-pain classes (J1); risk profiles (K1) | no days quotable | clinician referral criteria (K1, not read) | traction not recommended; no movement restriction in J1 |
| Rotator cuff pain | initial active rehab, escalate at 12 wk (J3) | refer after 12 wk | no improvement at 12 wk | none stated; pain-guided |
| Shoulder instability / SLAP | 5 phases: 0-3, 3-6, 6-12, >12 wk (B2 snippet); post-SLAP 0-3, 3-6, 6-12, >12 wk (N16) | contact sport 3-6 months (N16), 12-16 wk (B1) | criteria-based progression to contact (B2); full AROM wk 6, unilateral press >12 wk (N16) | end-range ER and ABD/ER 12 wk, resisted elbow flexion 6 wk (N16) |
| Patellofemoral pain | irritability-based (J4) | 12-week programme (T2, borderline) | dose matched to irritability | painful squat range |
| Patellar tendinopathy | isometric, isotonic, energy storage, return (N3) | none in the three leaflets | <3/10 to progress (N2); strength matches other leg + baseline in 24 h (N3) | squat beyond 90, tendon stretching, jumps/sprints while sore (N1) |
| ACL (reconstruction) | 4 phases day 1+, 4-12 wk, 3-6 mo, >6 mo (N4) | pivoting sport 12-18 months (N6); 9+ months (G1) | hop and strength 80% LSI to phase 3, 90% to phase 4 (N4) | loaded knee extension before wk 8, hamstring weights before wk 9 (N5, graft-specific) |
| Meniscus | no phases (J9); activity ASAP (N9) | small outer-edge tear heals 2-3 months (N9) | none numeric | none stated in sources read |
| Hamstring strain | healing phases 3-5 days / weeks / up to 2 yr (J7); running progression sequence | no fixed time; use days to pain-free walking | pain-free walk, jog, 70% run, direction change, 100% run | high-speed running, overloaded stretch |
| Groin / adductor | isometric then functional (N7, N8) | 3-4 months, up to 6 (N7) | squeeze <5/10, ideally 0-2 (T1, borderline) | stretching only if short (N7) |
| Elbow tendinopathy (lateral) | isometric then eccentric (J10, N11) | most settle in ~6 weeks (N12); 80-90% in 1-2 years (N11) | pain-free grip strength (J10) | gripping, twisting, lifting palm-down (N11, N12) |
| Wrist sprain | rest 24-72 h then gentle ROM (N13) | none | none | none beyond activity modification |
| Ankle sprain | acute 1-2 wk, postacute to 12 mo (J6) | 60% recover by 12 mo (J6) | no hard gate; balance, hop, dorsiflexion tests | brace; severe: immobilise up to 10 days |
| Achilles tendinopathy | tendon loading, no staged gates (J5) | success judged at 6-12 months (J5) | within pain tolerance (J5); <5/10 and next-morning rule (S1, borderline) | complete rest not advised |
| Neck pain | acute / subacute / chronic by type (J2) | whiplash recovery expected in 2-3 months (J2) | none numeric | none; serious-pathology screen (A) |
| Pec major (post-repair) | 0-3, 3-6, 6+ wk, 3+ months (N14) | strengthening repaired pec from 3 months | physio clearance | elbow not below shoulder on bench/fly, no heavy low-rep (N14) |
| Biceps (post-repair) | 0-2 wk, 6 wk limits, 3 months (N15) | heavy lifting 3+ months | surgeon review wk 6 | no forced extension, resisted flexion or supination for 6 wk (N15) |

### 4.2 What generalises into one generic protocol
These ideas are supported by at least two independent physio sources:
1. **Early protected movement, never total rest** (J5, N1, J6, J8, J2, N9).
2. **One pain rule for every loaded exercise:** progress only if the current step causes below 3/10 (N2) and does not make next-day pain worse (N1); stay under about 5/10 during and settled by the next morning (S1, T1 borderline). A flare means drop back one step.
3. **Order of loading: isometric, then slow isotonic/eccentric, then fast/plyometric, then sport-specific** (N3, N7, J7, J10, J5). Heavy-slow work is endorsed where sources give a dose.
4. **Graded return of running and jumping:** an explicit sequence of pain-free walking, jogging, 70% run, direction change, full speed (J7), and walk/jog intervals (N4). Impact comes last.
5. **Gate on function and symptoms, not only time:** swelling not worsening, ROM, then strength/hop symmetry (N4, N5). Only the symptoms part (pain, swelling, ROM by self-check) can be self-reported; strength and hop symmetry need a clinician.
6. **Red flags that stop the protocol:** suspected fracture/dislocation, locking, sudden deformity or loss of function (Grade III hamstring, complete tendon tear), rising swelling or pain with lost ROM (N5 arthrofibrosis), neurological signs, fever, wound problems (N14, N15). (Each needs its own fixed wording; physio sources give lists only for neck (J2), wrist (N13), rotator cuff (J3) and hamstring grade III (J7).)
7. **Clinician-owned items stay out of the app** (2.2).

### 4.3 What needs an injury-specific protocol
- ACL reconstruction (graft type, hop/strength symmetry, running start, arthrofibrosis watch).
- Tendinopathies (patellar, Achilles, lateral elbow, rotator cuff): isometric, isotonic and energy-storing dosing and sport tests differ.
- Hamstring strain: running-progression sequence and eccentric content.
- Shoulder repairs/instability: end-range external rotation limits and sling timing.
- Pec major and biceps repairs: elbow/arm position and resisted-flexion limits.
- Wrist: nothing from physio sources; the wrist cannot be encoded beyond "activity modification and graded return".
- Spine: non-surgical sciatica has no physio-supported movement restrictions; the spine tags should not be applied to it without a source.
- Meniscus: no physio-supported movement restrictions found.

### 4.4 Implications for the spec's generic protocol (for the owner to weigh) [mine]
- R0 as "injured area paused" is stricter than any physio source for non-surgical injuries. Sources support protected movement and loading within tolerance (N1, J5, J6). For surgery the clinician's limits rule.
- Path B minimum days (14 d, 6 wk, 12 wk, 6 mo) match no source. Physio sources give expectation windows (ankle acute 1-2 wk; hamstring 3-5 day inflammation; tendinopathy referral at 12 weeks (J3); ACL 9-12 months minimum (N6)). Keep the days as `placeholder: true` and say "not from a guideline".
- The `limitRange` and `noImpact` restrictions are the ones physio sources use in practice (N1: squat not beyond 90, no jumps/sprints while sore).
- Path B cannot auto-verify strength/hop symmetry (ACL, ankle, hamstring); the gate must become a "my physio cleared me" tick, as in path A.

## 5. Vocabulary gaps (movements the physio sources restrict that the app cannot tag today) [mine]
- Grip/forearm: wrist extension/flexion, supination (elbow tendinopathy, biceps repair).
- Hip adduction and adductor loading (groin).
- Pivot/cutting/change of direction (ACL, ankle, hamstring running progression, meniscus).
- Knee flexion depth beyond 90 degrees (patellar tendinopathy N1), as a range tag for the knee.
- End-range shoulder external rotation and abduction + external rotation (SLAP, instability).
- Hand behind back / internal rotation (pec repair).
- Eccentric / tempo / heavy-low-rep as prescription properties, not tags (Nordic, Copenhagen, "avoid high weights with low reps").
- Open-chain vs closed-chain knee extension (ACL wk 8 limit).
- Pain-monitored running intervals (a prescription, not a tag).

## 6. Open questions for the product owner
1. Are the borderline sources (S1, T1, G1, T2) acceptable? The numeric pain rule rests on them, since no JOSPT CPG gives numbers. If not, the pain gate has only N1/N2 (leaflet-level).
2. Is a hospital physiotherapy leaflet enough as a `ref`, or should the generic protocol cite only JOSPT/KNGF CPGs and leave leaflet numbers as `placeholder: true`?
3. Should US hospital physio protocols (MGH, HSS) count? They would fill pec major, SLAP, hamstring and biceps non-operative gaps. I have not read them.
4. For non-surgical injuries should R0 allow protected loading (isometric, walking, rest of body at conservative loads) rather than "paused"? The physio sources point that way.
5. Strength or hop symmetry (80/90%) cannot be measured in Rafeqi. Do you want path B to refuse to advance past R2 for ACL, ankle and hamstring injuries until a clinician tick, as path A does?
6. Which injuries get a specific protocol first? Evidence is best for: ACL reconstruction (N4, N5, N6), patellar tendinopathy (N1-N3), Achilles (J5), hamstring (J7), lateral ankle sprain (J6), lateral elbow (J10).
7. Medial elbow, wrist, non-operative pec major, non-operative biceps and non-operative SLAP/instability have no accessible physio guideline. Should they use the generic protocol with `placeholder: true` numbers and an "ask your physio" banner?
8. Should the app show the typical-timing ranges at all (e.g. ACL 9-12 months, ankle acute 1-2 weeks)? The spec's anti-goal says a typical timing must not read as medical instruction; these ranges are expectation only.
9. Red-flag text: only neck (J2), wrist (N13), rotator cuff (J3), hamstring grade III (J7) have physio-authored lists. The spec's emergency/urgent lists for back, knee, ankle, shoulder need a source or stay clearly "Rafeqi safety rule" with a physio-quality reference you approve.

## 7. Sources I could not access (and why)
- Melbourne ACL Rehabilitation Guide 2.0 (Filbay and Grindem, BJSM 2023): PMC page blocked by a browser check; BJSM page not fetched.
- OUH (Oxford University Hospitals) adductor-related groin pain physiotherapy booklet: SSL handshake failure.
- Royal Berkshire non-operative meniscal tear leaflet: HTTP 404.
- Full text of the JOSPT patellofemoral pain CPG (jospt.org returned HTML, not a PDF; only the decision-tree/infographic PDFs were readable).
- KNGF guidelines: Dutch-language site not opened; only the 2024 LBP/LRS abstract was read; the KNGF ankle guideline only as a snippet.
- BESS 2026 shoulder instability guideline full text (snippet only).
- Chartered Society of Physiotherapy: a search found no CSP guidance on injury loading or pain monitoring; only continuing-education courses and a whiplash patient leaflet (not read).
- Physiotherapy New Zealand and Canadian Physiotherapy Association: a search found no current practice guideline on these injuries (a 2004 NZ shoulder and 2003 NZ knee guideline were only listed by a secondary page).
- Australian Physiotherapy Association / Sports Medicine Australia: the search surfaced a physio-journal appraisal of pain management in acute musculoskeletal injury but not the guideline; not read.
- Excluded for owner's rule, though read: the Dutch multidisciplinary anterior knee pain guideline (PFP and patellar tendinopathy), commissioned by the sports medicine association (PMC11792096).
- A Kings College Hospital patellar tendinopathy leaflet was read and excluded: it contains an obvious error (mentions "strength of your ankle") and the owner's rule asks for physio authorship.
