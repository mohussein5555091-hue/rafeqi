// Domain types shared by the mock data, the data layer and the screens.
// Anything the user reads that comes from the backend is LocalizedText so
// the API can return both languages (or the backend can pick one later).

export type Lang = 'en' | 'ar';
export type LocalizedText = { en: string; ar: string };
export type ISODate = string; // "2026-09-28"
export type Weekday = 'sat' | 'sun' | 'mon' | 'tue' | 'wed' | 'thu' | 'fri';

/** The one status language used across the app. */
export type Status = 'onTrack' | 'attention' | 'warning';

export type BodyRegion =
  | 'head' | 'neck' | 'chest' | 'abdomen' | 'upperBack' | 'lowerBack'
  | 'shoulderL' | 'shoulderR' | 'armL' | 'armR' | 'forearmL' | 'forearmR'
  | 'hipL' | 'hipR' | 'thighL' | 'thighR' | 'kneeL' | 'kneeR'
  | 'shinL' | 'shinR' | 'ankleL' | 'ankleR';

// ── User & questionnaire ─────────────────────────────────────────────
/** `maintain` is for nutrition only (keep the weight); the others are for a full plan. */
export type Goal = 'loseFat' | 'buildMuscle' | 'recomp' | 'strength' | 'maintain';
/** What the person wants from Rafeqi: a full plan (training + nutrition) or nutrition only (no workout plan). */
export type PlanMode = 'full' | 'nutrition';
export type Pace = 'gentle' | 'steady' | 'faster';
export type Experience = 'beginner' | 'intermediate' | 'advanced';
export type TrainingLocation = 'gym' | 'homeDumbbells' | 'bodyweight';
/** Outside training: mostly sitting / on my feet part of the day / a physically active job (the activity level for calories). */
export type DailyActivity = 'sitting' | 'onFeet' | 'active';
export type FastingHabit = 'ramadan' | 'intermittent';

/** With pregnancy: a trimester, breastfeeding, or gave birth and not breastfeeding (data/rules/safety.yaml pregnancy). */
export type PregnancyStage = 'first' | 'second' | 'third' | 'breastfeeding' | 'postpartum';

export interface HealthAnswers {
  heartCondition: boolean;
  diabetes: boolean;
  pregnancy: boolean;
  recentSurgery: boolean;
  exerciseMedication: boolean;
  kidneyDisease: boolean;
  /** Only with pregnancy: yes; null when not answered. */
  pregnancyStage: PregnancyStage | null;
  /** Only with recentSurgery: yes. The limits ease off in steps by them (backend engine/health.py). */
  surgeryDate: ISODate | null;
  surgeryCleared: boolean;
}

/** The "Your calories" step: kcal a day under the recommended ones (null = the recommended calories). */
export interface CalorieChoice { calorieChoice: number | null; doctorOk: boolean }
/** One number the person may choose, worked out by the backend. needsDoctor: only with "my doctor agreed". */
export interface CalorieOption { calories: number; proteinG: number; carbsG: number; fatG: number; weeklyChangeKg: number; needsDoctor: boolean }
/** Backend: GET /api/onboarding/calories. options[0] is the recommended calories, the last one the lowest allowed. */
export interface CalorieOptions extends CalorieChoice {
  recommended: number;
  maintenance: number;
  options: CalorieOption[];
  /** Why the calories can't be lowered at all. */
  locked: 'kidney' | 'pregnancy' | 'underweight' | 'recovery' | null;
}

/** How much the person can get: kg a month as bought, eggs a day, cups of Greek yogurt and scoops of whey a week.
 * null = no limit, 0 = none. Never prices. */
export interface MonthlyAmounts {
  chickenKg: number | null; meatKg: number | null; fishKg: number | null; eggsPerDay: number | null;
  yogurtCupsPerWeek: number | null; wheyScoopsPerWeek: number | null;
}

export interface FoodPreferences {
  mealsPerDay: 2 | 3 | 4 | 5;
  dislikes: string[]; // food ids, see FOOD_OPTIONS
  allergies: string[];
  fasting: FastingHabit[];
  cookingMinutes: 15 | 30 | 60;
  monthlyAmounts: MonthlyAmounts;
  /** simple: a few meals, repeated for 2-3 days, so lunch and dinner are cooked once. */
  mealVariety: 'simple' | 'varied';
}

export interface User {
  id: string;
  firstName: LocalizedText;
  lastName: LocalizedText;
  email: string;
  sex: 'male' | 'female';
  age: number;
  heightCm: number;
  weightKg: number;
  waistCm?: number;
  planMode: PlanMode;
  goal: Goal;
  pace: Pace;
  experience: Experience;
  daysPerWeek: 2 | 3 | 4 | 5 | 6;
  sessionMinutes: 45 | 60 | 75 | 90;
  location: TrainingLocation;
  /** Empty for people who answered before the question existed (counted as on their feet until they answer). */
  dailyActivity?: DailyActivity;
  health: HealthAnswers;
  food: FoodPreferences;
  calories: CalorieChoice;
  /** A health answer that still counts keeps the plan careful. */
  conservative: boolean;
  language: Lang;
  theme: 'light' | 'dark' | 'system';
  memberSince: ISODate;
  /** The questionnaire is finished (until then every page leads back to it). */
  onboardingComplete: boolean;
  /** A plan has been built (after onboarding, until then the plan pages wait for it). */
  hasPlan: boolean;
}

/** What the onboarding questionnaire produces (also used to regenerate). The numbers start empty until typed. */
export type QuestionnaireAnswers = Pick<User,
  'sex' | 'waistCm' | 'planMode' | 'goal' | 'pace' |
  'daysPerWeek' | 'sessionMinutes' | 'location' | 'dailyActivity' | 'health' | 'food' | 'calories'> & {
    age?: number; heightCm?: number; weightKg?: number; injuries: InjuryInput[];
    /** Required: nothing is picked until the person chooses (it decides the program and the starting weights). */
    experience?: Experience;
  };

// ── Plan ─────────────────────────────────────────────────────────────
export interface ExerciseSwap {
  injuryId: string;
  /** The injured body area the swap is for. */
  region: BodyRegion;
  fromName: LocalizedText;
  toExerciseId: string;
  reason: LocalizedText;
}

export interface Plan {
  id: string;
  createdAt: ISODate;
  calories: number;
  maintenanceCalories: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
  /** Daily water guide in litres (about 1 ml per kcal, advice only). */
  waterL: number;
  rationale: { calories: LocalizedText; protein: LocalizedText; carbs: LocalizedText; fat: LocalizedText };
  program: {
    name: LocalizedText;
    daysPerWeek: number;
    totalWeeks: number;
    currentWeek: number;
    why: LocalizedText;
    /** kind: what the day trains, for the week strip ("Upper" / "Lower" / "Full"). */
    schedule: { day: Weekday; sessionId?: string; kind?: 'upper' | 'lower' | 'full' }[];
  };
  injurySwaps: ExerciseSwap[];
  /** true when a health-check answer was "yes" → lighter loads, lower RPE. */
  conservative: boolean;
}

export type PlanGenerationStep = 'calories' | 'program' | 'injuries' | 'meals';

export type OnboardingStep = 'about' | 'goal' | 'training' | 'injuries' | 'health' | 'food' | 'calories' | 'review';
/** Backend: GET /api/onboarding. The answers so far, and the step to resume at. */
export interface OnboardingState { answers: QuestionnaireAnswers; step: OnboardingStep; completed: boolean }

// ── Training ─────────────────────────────────────────────────────────
/** Where an exercise's demonstration media comes from (shown as a credit on the detail page). */
export interface MediaSource {
  name: string; // "Free Exercise DB"
  url: string;
  license: string; // "Unlicense (public domain)"
  note?: LocalizedText; // e.g. "Closest match: standing variation"
}

/** strength: in the program · cardio · mobility: warm-up moves · stretch: cool-down. All have the same how-to page. */
export type ExerciseType = 'strength' | 'cardio' | 'mobility' | 'stretch';

export interface Exercise {
  id: string;
  type: ExerciseType;
  name: LocalizedText;
  /** One line: what the exercise is and what it trains. */
  description: LocalizedText;
  /** Demonstration image (start position); also used as the row thumbnail. */
  imageUrl?: string;
  /** Extra frames (e.g. end position) played in a loop like a GIF, after imageUrl. */
  imageFrames?: string[];
  /** Opens in a new tab. For now a YouTube search; real links come from the program PDFs. */
  videoUrl?: string;
  mediaSource?: MediaSource;
  muscles: { primary: BodyRegion[]; secondary: BodyRegion[] };
  muscleNames: LocalizedText;
  instructions: LocalizedText[];
  cues: LocalizedText[];
  mistakes: LocalizedText[];
  alternatives: { exerciseId?: string; name: LocalizedText; kind: 'easier' | 'injuryFriendly' | 'equipment' | 'noEquipment'; imageUrl?: string;
    /** The equipment it uses, e.g. "cable machine" (for "Different equipment: …"). */
    equipment?: LocalizedText }[];
}

/**
 * One exercise's result. Logged in one tap ("Done as planned") or one row when something was different.
 * The backend stores it as one set_logs row per set, all with the same reps and weight.
 */
export interface ExerciseResult {
  sets: number; reps: number; weightKg: number; struggled: boolean;
  /** Logged set by set ("Log each set") with sets that differ: reps and weight of each. sets / reps / weightKg sum it up. */
  perSet?: SetResult[];
}
export interface SetResult { reps: number; weightKg: number }

/** Why the target is what it is (data/rules/progression.yaml). */
/** findWeight: an exercise the person swapped in, with no history yet: a light suggestion to find their weight.
 * heldAtLimit: recovery mode, the weight stays at the surgeon's lifting limit. */
export type TargetReason = 'start' | 'addReps' | 'addWeight' | 'repeat' | 'dropWeight' | 'findWeight' | 'deload' | 'heldAtLimit';
export interface Target { sets: number; reps: number; weightKg: number; reason: TargetReason }

export interface SessionExercise {
  exerciseId: string;
  sets: number;
  reps: string; // "8–10", "10 each side"
  restSec: number;
  rpe: number; // target effort (RPE)
  /** Changed for an injury (swapped / added), or swapped by the person (user) with their reason. */
  swap?: ExerciseSwapInfo;
  lastTime?: ExerciseResult;
  /** This session's exact target, from last time and the progression rules. "Done as planned" saves exactly this. */
  target: Target;
  weightStepKg?: number;
}

export type SwapReason = 'equipment' | 'busy' | 'cantDo' | 'pain';
export type ExerciseSwapInfo =
  | { kind: 'swapped' | 'added'; injuryId: string; region: BodyRegion }
  | { kind: 'focus'; muscle: FocusMuscle }
  | { kind: 'user'; scope: 'today' | 'always'; reason: SwapReason; why: LocalizedText; fromExerciseId: string; swapId?: string };

/** An exercise to swap to: same movement and muscles, fits the equipment and injuries, with the target it starts at. */
export interface ExerciseAlternative { exerciseId: string; name: LocalizedText; imageUrl?: string; muscleNames: LocalizedText; target: Target }

/** A "from now on" swap in effect (can be undone from the exercise's page). */
export interface ActiveSwap {
  id: string; fromExerciseId: string; toExerciseId: string; reason: SwapReason; why: LocalizedText;
  fromName: LocalizedText; toName: LocalizedText; createdAt: string;
}

/** Before every session: easy movement, mobility moves for the day's muscles, then lighter sets of the first exercise. */
export interface Warmup {
  minutes: number;
  general?: { exerciseId: string; minutes: number };
  moves: { exerciseId: string; amount: LocalizedText }[];
  rampUp?: { exerciseId: string; sets: { pct: number; reps: number; weightKg: number }[] };
  /** Moves left out because they'd hurt an injury, with why. */
  skipped: { exerciseId: string; why: LocalizedText }[];
  /** Optional extra for people with a foam roller; never needed to tick the warm-up. `minutes` is [low, high]. */
  foamRoll?: { exerciseId: string; minutes: [number, number] };
  done: boolean;
}

/** After every session: stretches for the muscles trained, then slow breathing. */
export interface Cooldown {
  minutes: number;
  stretches: { exerciseId: string; seconds: number; eachSide: boolean }[];
  breathing?: { exerciseId: string; minutes: number };
  /** Optional extra for people with a foam roller; never needed to tick the cool-down. `minutes` is [low, high]. */
  foamRoll?: { exerciseId: string; minutes: [number, number] };
  done: boolean;
}

export interface CardioSession {
  exerciseId: string;
  minutes: number;
  intensity: 'easy' | 'moderate';
  intensityName: LocalizedText;
  when: 'restDay' | 'afterLifting';
  done?: { minutes: number };
}

/** One training session ("Workout"): lifting (strength), or a rest day with cardio. */
export interface Workout {
  id: string;
  kind: 'strength' | 'cardio';
  name: LocalizedText;
  day: Weekday;
  date: ISODate;
  status: 'done' | 'today' | 'planned' | 'missed';
  /** The program's lighter week: sets and effort are already lowered, weights stay at last time's. */
  lighter?: boolean;
  /** Moved this week from the program's own day ("Do this workout today" / "Move to another day"). */
  movedFrom?: Weekday;
  estMinutes: number;
  warmupMinutes: number;
  exercises: SessionExercise[];
  summary?: { minutes: number; setsDone: number; setsTotal: number; painByInjury: Record<string, number> };
  /** What was logged, once the session is finished. */
  log?: WorkoutLog;
  warmup?: Warmup;
  cooldown?: Cooldown;
  /** Cardio that day: after lifting, or the whole session on a rest day. */
  cardio?: CardioSession;
}

export interface WorkoutLog {
  /** "How hard was today's workout?" 1–10, asked once at the end. */
  effort: number;
  results: Record<string, ExerciseResult>; // by exerciseId; an exercise that was skipped has no entry
}

/** The muscles one can focus on (training.yaml focus.muscles). */
export type FocusMuscle = 'shoulders' | 'chest' | 'back' | 'biceps' | 'triceps' | 'quads' | 'hamstrings' | 'glutes' | 'calves';

/** Muscle focus (GET /api/me/focus): the current block and every muscle with whether it can be chosen now.
 *  status: off | active | suggestEnd (6+ weeks done: Home asks) | ended (8 weeks: the plan is back to normal) |
 *  paused (a recovery stage) | refused (an injury, or a beginner). */
export interface FocusState {
  muscle: FocusMuscle | null;
  since: ISODate | null;
  weeksDone: number;
  blockWeeks: { min: number; max: number };
  level: QuestionnaireAnswers['experience'];
  status: 'off' | 'active' | 'suggestEnd' | 'ended' | 'paused' | 'refused';
  why?: LocalizedText;
  options: { id: FocusMuscle; name: LocalizedText; refused: 'beginner' | 'injury' | null; why: LocalizedText | null }[];
}

/** The equipment where the person trains (bodyweight is always there), each available or missing. */
export interface EquipmentState {
  location: QuestionnaireAnswers['location'];
  items: { id: string; name: LocalizedText; available: boolean }[];
}

/** Profile → "Your program": the book programs to choose from, what the plan follows and a choice waiting for next week. */
export interface ProgramCard {
  id: string;
  name: LocalizedText;
  /** The days a week the program offers, and the one closest to what the person trains now. */
  days: number[];
  daysPerWeek: number;
  sessionMinutes: number;
  style: LocalizedText | null;
  /** The books' advice when the program is made for more experienced lifters (it informs, it doesn't block). */
  advice: LocalizedText | null;
}
export interface ProgramChoiceState {
  /** What the plan follows this week; null before a plan exists or when there is no training program. */
  current: { templateId: string; name: LocalizedText; daysPerWeek: number } | null;
  /** The chosen program in force this week; null = Rafeqi's pick. */
  choice: string | null;
  automatic: { id: string; name: LocalizedText };
  /** The days a week they train now, and the Saturday a choice made today starts. */
  daysPerWeek: number;
  nextWeek: string;
  pending: { programId: string | null; name: LocalizedText; from: string; daysPerWeek: number; dayNames: LocalizedText[] } | null;
  programs: ProgramCard[];
}

/** A day this week an upcoming session could move to, or why not. */
export interface MoveOption {
  date: ISODate;
  day: Weekday;
  ok: boolean;
  why?: 'dayTaken' | 'tooClose' | 'past';
  other?: { name: LocalizedText; day: Weekday };
}

export interface WorkoutWeek {
  /** The program's own name ("Full body (sample)", "Upper / Lower (sample)"). */
  programName: LocalizedText;
  weekNumber: number;
  totalWeeks: number;
  start: ISODate;
  end: ISODate;
  deloadWeek: number;
  /** The lighter week: which week the program plans it, and whether it's this week (planned, or after a hard check-in). */
  deload: { week: number | null; thisWeek: boolean; byCheckIn: boolean; setsMinus: number; rpeMinus: number };
  sessions: Workout[];
  cardio: { sessionsPerWeek: number; stepsPerDay: number; why: LocalizedText };
}

// ── Nutrition ────────────────────────────────────────────────────────
export type MealSlot = 'breakfast' | 'lunch' | 'snack' | 'dinner' | 'suhoor' | 'iftar'; // suhoor / iftar: Ramadan days

export interface Meal {
  id: string;
  slot: MealSlot;
  time: string; // "08:30"
  name: LocalizedText;
  /** A simple week's lunch or dinner: cook it today for that many days, or it was cooked on an earlier day. */
  cook?: { days: number } | { cookedOn: Weekday };
  /** The protein and carb foods with their amounts ("175 g cooked", "75 g raw", "2 eggs"), then one line naming the fibre foods. */
  parts: MealPart[];
  kcal: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
  recipeId?: string;
  /** Which animated picture to show (the recipe's family in the catalogue); drawn by components/MealArt.tsx. */
  visual?: MealFamily;
  eaten?: boolean;
  /** Its place among the day's meals of the same time (a second snack is 1). */
  position: number;
  /** What was eaten instead ("I ate something else"); id "skipped" when it was skipped. The planned numbers above stay. */
  ate?: DayMacros & { id: string; size: PortionSize | null; name: LocalizedText | null };
  /** What the meal is made of, after the person's removals and replacements (this meal's grams). */
  ingredients?: MealIngredient[];
  /** The planned grams of the foods the engine moved after an ingredient change ({foodId: grams}). */
  changedFrom?: Record<string, number>;
}

export type PortionSize = 'small' | 'medium' | 'large';
/** A common dish in the "I ate something else" list, with estimated numbers for each size. */
export interface QuickMeal { id: string; name: LocalizedText; sizes: Record<PortionSize, DayMacros> }

export type MealPart =
  | { part: 'protein' | 'carb'; foodId: string; name: LocalizedText; grams: number; amount: LocalizedText }
  | { part: 'fibre'; name: LocalizedText };

/** A meal the Swap sheet offers instead (sized by the engine to keep the day on target). */
export interface SwapOption {
  id: string;
  slot: MealSlot;
  time: string;
  name: LocalizedText;
  /** Its two biggest foods with grams: "Chicken breast 150 g · Basmati rice 75 g". */
  portions: LocalizedText;
  kcal: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
  recipeId: string;
}

// ── Removing an ingredient (backend/app/views/ingredients.py) ──
export type RemoveReason = 'dislike' | 'unavailable'; // "I don't like it" / "Not available right now"
export type RemoveScope = 'meal' | 'always'; // "Just this meal" / "Always"
export interface MealIngredient {
  foodId: string;
  name: LocalizedText;
  grams: number;
  amount: LocalizedText;
  /** What makes the dish: removing it means swapping the meal. */
  essential: boolean;
  status: 'kept' | 'removed' | 'replaced';
  replacement?: { foodId: string; name: LocalizedText; grams: number; amount: LocalizedText };
  change?: { reason: RemoveReason; scope: RemoveScope };
}
export interface IngredientReplacement { foodId: string; name: LocalizedText; grams: number; kcal: number; proteinG: number; carbsG: number; fatG: number }
export interface ReplacementOptions { foodId: string; name: LocalizedText; essential: boolean; role: string; options: IngredientReplacement[] }
/** What the engine changed on a day after an ingredient change, and a snack when the dials couldn't close the gap. */
export interface DayNote {
  lines: LocalizedText[];
  /** `food` and `grams`: the snack's main food and how much ("Greek yogurt 200 g"). */
  snack: { recipeId: string; name: LocalizedText; food: LocalizedText; grams: number; kcal: number; protein: number } | null;
  onTarget: boolean;
}

export interface MealDay {
  date: ISODate;
  day: Weekday;
  isTrainingDay: boolean;
  meals: Meal[];
  /** The meals added up, and the plan's targets (the day lands within ±50 kcal). */
  totals: DayMacros;
  targets: DayMacros;
  /** Today or an earlier day of this week: "I ate something else" is offered. */
  canLog: boolean;
  /** What the day really came to, once something else was logged. */
  eaten?: DayMacros;
  note?: DayNote;
  /** A Ramadan day (suhoor and iftar): the water tip, and the warning for people with diabetes. */
  ramadanTip?: LocalizedText;
  ramadanWarning?: LocalizedText;
  /** This plan has no meals on purpose (kidney disease): why, and who to ask instead. */
  noMeals?: LocalizedText;
}

export interface MealWeekDay {
  date: ISODate;
  day: Weekday;
  kcal: number;
  main: LocalizedText;
  others: LocalizedText;
}

export interface DayMacros { kcal: number; proteinG: number; carbsG: number; fatG: number }

/** The 23 meal families (MEAL_FAMILIES in backend/app/food_catalogue.py); each has an animated picture in components/MealArt.tsx. */
export type MealFamily =
  | 'chicken_rice' | 'molokhia' | 'ful' | 'egg_pan' | 'fish' | 'oats' | 'yogurt' | 'pasta' | 'tagine' | 'wrap' | 'toast' | 'salad'
  | 'soup' | 'stuffed' | 'eggs' | 'pancakes' | 'steak' | 'shrimp' | 'pizza' | 'fruit_nuts' | 'shake' | 'rice_cakes' | 'sambousek';

export type RecipePart = 'protein' | 'carb' | 'fibre' | 'fixed';
export type RecipeItem = Pick<MealIngredient, 'name' | 'amount'> & Partial<MealIngredient> & { everyday: LocalizedText | null };

export interface Recipe {
  id: string;
  visual?: MealFamily;
  name: LocalizedText;
  prepMin: number;
  cookMin: number;
  fridgeDays: number;
  kcal: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
  /** Quantities are already scaled to the user's portion. With a meal, each says if it was removed or replaced. */
  ingredients: (Pick<MealIngredient, 'name' | 'amount'> & Partial<MealIngredient>)[];
  /** The same ingredients by part (protein, carb, fibre, then sauces and spices), each with this meal's grams and the everyday measure. */
  groups: { part: RecipePart; items: RecipeItem[] }[];
  /** The meal this recipe page belongs to (opened from its card): Remove / Undo act on it. */
  mealId?: string;
  mealDate?: ISODate;
  steps: { text: LocalizedText; timerSec?: number }[];
  storage: LocalizedText;
  reheating: LocalizedText;
  /** The recipe book's video for this recipe, when it has one. */
  videoUrl?: string;
  /** Where it comes from: "Diet & Cheat Book 1, p. 34", or "Rafeqi" for its own staples. */
  source: string;
}

// ── Groceries ────────────────────────────────────────────────────────
export type GroceryCategory = 'produce' | 'meat' | 'dairy' | 'bakery' | 'pantry' | 'spices';
export type GroceryUnit = 'kg' | 'g' | 'L' | 'ml' | 'pcs' | 'loaves' | 'cups' | 'jars';

/** Generic item names only — never brands. */
export interface GroceryItem {
  id: string;
  name: LocalizedText;
  category: GroceryCategory;
  qty: number;
  unit: GroceryUnit;
  period: 'week' | 'month';
  checked: boolean;
  haveIt: boolean;
}

export interface GroceryList {
  weekNumber: number;
  start: ISODate;
  end: ISODate;
  changeNote?: LocalizedText; // shown when the plan update changed the list
  items: GroceryItem[];
  /** What the plan uses of the amounts the person can get: kg a month, eggs on the day with the most, cups and scoops a week. */
  amounts?: { group: 'chicken' | 'meat' | 'fish' | 'eggs' | 'yogurt' | 'whey'; used: number; limit: number }[];
  /** The plan has no meals on purpose, so there is nothing to buy (see MealDay.noMeals). */
  noMeals?: LocalizedText;
}

export interface PantryItem {
  id: string;
  name: LocalizedText;
  level: 'plenty' | 'low' | 'untracked';
}

// ── Injuries ─────────────────────────────────────────────────────────
export type InjuryType = 'joint' | 'tendon' | 'strain' | 'sprain' | 'postSurgery' | 'unsure';
export type InjuryStatus = 'active' | 'recovering' | 'resolved';

export interface InjuryInput {
  region: BodyRegion;
  side: 'left' | 'right' | 'both' | 'none';
  type: InjuryType;
  severity: 1 | 2 | 3 | 4 | 5;
  painfulMovements: string[]; // movement ids, see MOVEMENT_OPTIONS
  restrictions: string[]; // restriction ids, see RESTRICTION_OPTIONS
}

export interface Injury extends InjuryInput {
  id: string;
  status: InjuryStatus;
  since: ISODate;
  painLog: { date: ISODate; pain: number }[];
  avoided: { from: LocalizedText; to: LocalizedText }[];
  redFlags: { sharpPain: boolean; swelling: boolean; numbness: boolean; worsening: boolean };
  /** A red flag paused this area: no exercises for it until it's checked by a professional. */
  paused?: boolean;
}

// ── Weekly check-in & review ─────────────────────────────────────────
export type Obstacle = 'work' | 'travel' | 'illness' | 'motivation' | 'fasting' | 'other';
export type Scale5 = 1 | 2 | 3 | 4 | 5;

export interface CheckIn {
  id: string;
  weekNumber: number;
  submittedAt?: string;
  body: {
    weightKg?: number; // empty until typed (last week's weight is the placeholder)
    measurementsCm: { waist?: number; hips?: number; chest?: number; arm?: number; thigh?: number };
    photos: { front?: string; side?: string; back?: string }; // private storage keys
  };
  training: {
    sessionsDone: number;
    sessionsPlanned: number;
    difficulty: Scale5;
    soreness: Scale5;
    exerciseFeedback: { exerciseId: string; feel: 'tooEasy' | 'tooHard' | 'uncomfortable' }[];
  };
  injuries: { injuryId: string; pain: number; trend: 'better' | 'same' | 'worse' }[];
  newPainRegions: BodyRegion[];
  redFlags: { sharpPain: boolean; swelling: boolean; numbness: boolean };
  nutrition: { adherencePct: number; hunger: Scale5; mealsToChange: string[]; moreOf: string[]; lessOf: string[] };
  life: { sleep: Scale5; energy: Scale5; stress: Scale5; daysAvailable: number; obstacles: Obstacle[] };
  note?: string; // max 300 characters
}

export interface ReviewChange {
  kind: 'calories' | 'exercise' | 'injury' | 'meals';
  what: LocalizedText;
  why: LocalizedText;
  citation: LocalizedText; // the book a recommendation comes from
}

export interface WeeklyReview {
  id: string;
  weekNumber: number;
  start: ISODate;
  end: ISODate;
  state: 'ready' | 'pending' | 'failed';
  status: Status;
  summary: LocalizedText;
  shortSummary: LocalizedText;
  stats: { weightChangeKg: number; sessionsDone: number; sessionsPlanned: number; pain?: number };
  changes: ReviewChange[];
  focus: LocalizedText[];
  groceryUpdate?: { note: LocalizedText };
}

// ── Body weight (one entry per day; the check-in weight is saved here too) ──
export interface WeightLog {
  id: string;
  date: ISODate;
  weightKg: number;
  source: 'daily' | 'checkin';
}

// ── Progress ─────────────────────────────────────────────────────────
export interface Progress {
  since: ISODate;
  weights: { id: string; date: ISODate; kg: number; source: 'daily' | 'checkin' }[];
  /** Only what was measured. A check-in's (dated the day it was sent) stay as sent; ones added from Progress can change. */
  measurements: { id: string; date: ISODate; source: 'checkin' | 'manual'; waist?: number; hips?: number; chest?: number; arm?: number; thigh?: number }[];
  lifts: { exerciseId: string; name: LocalizedText; unit: LocalizedText; points: { date: ISODate; kg: number }[] }[];
  records: { exerciseId: string; name: LocalizedText; date: ISODate; value: LocalizedText }[];
  photos: { date: ISODate; view: 'front' | 'side' | 'back'; url?: string }[];
}

/** Backend: GET /api/checkins/draft. A check-in pre-filled from this week, with last week's numbers to compare. */
export interface CheckInDraft {
  draft: CheckIn;
  last: { weightKg: number; measurementsCm: Record<string, number> };
  mealOptions: { id: string; name: LocalizedText }[];
}

// ── Dashboard (aggregated by the data layer) ────────────────────────
/** One line of Home's "What changed" card. because: the answers that changed (the "Why this plan" answer names). */
export type PlanChange =
  | { kind: 'calories' | 'protein'; from: number; to: number; because: string[]; why?: LocalizedText }
  | { kind: 'training'; to: 'careful' | 'easing' | 'normal'; because: string[] }
  | { kind: 'meals'; because: string[] };
/** GET /api/plan/changes: the current plan against the version last seen; no changes = no card. */
export interface PlanChanges { version: number; changes: PlanChange[] }

export interface Dashboard {
  user: User;
  plan: Plan;
  today: Workout | null;
  nextSession: Workout | null;
  mealDay: MealDay;
  nextCheckIn: { date: ISODate; due: boolean };
  injuries: Injury[];
  latestReview: WeeklyReview | null;
  weightAvgKg: number;
  /** Today's entry, if already logged (the dashboard's quick "log today's weight"). */
  weightToday: WeightLog | null;
  weightChangeKg: number;
}

// ── "Why this plan" (GET /api/plan/why): every decision, built from the engine's stored reasons and the rule files ──
export type WhyGroupId = 'calories' | 'protein' | 'carbsFat' | 'water' | 'program' | 'schedule' | 'volume' | 'startWeights' | 'progression'
  | 'deload' | 'warmup' | 'cooldown' | 'cardio' | 'exercises' | 'meals' | 'review';
/** One questionnaire answer a rule used. `key` is the answer's name (sex, weight_kg, injuries, checkin, …). */
export interface WhyAnswer { key: string; value: unknown }
/** Where a rule comes from. Placeholders aren't from a book yet: only `text` (what will be checked) is given. */
/** kind: "book" = from the person's books; "formula" = a standard published formula (book… is its original source);
 *  "safety" = a Rafeqi safety rule (deliberately conservative, not from a book; `text` says what it protects);
 *  "placeholder" = not yet from a book. */
export interface WhySource { placeholder: boolean; kind: 'book' | 'formula' | 'safety' | 'placeholder'; text: string; book?: string; chapter?: string | null; page?: string; quote?: LocalizedText;
  /** A recovery rule's public guideline (organisation and title, with a quote in our own words): still a Rafeqi safety rule. */
  guideline?: { org: string; title: string; url: string; date: string; quote: LocalizedText };
  /** Numbers in this rule that no source gives yet (rule file keys such as "walking"): shown as "not yet from a source". */
  placeholderFields?: string[];
  /** Published guidelines and papers the rule was checked against that match it or that it sits inside. */
  checkedAgainst?: WhyCheck[] }
/** One published check of a rule (data/rules/*.yaml `sources`; a source that differs is never sent). */
export interface WhyCheck { title: string; org: string; year: number; supports: 'exact' | 'range'; url: string; quote: LocalizedText; note?: LocalizedText }
export interface WhyDecision {
  rule: string; group: WhyGroupId; context: LocalizedText | null; answers: WhyAnswer[];
  /** The rule file section it comes from ("training.start_load"): repeated decisions are grouped under it. */
  ruleKey: string;
  summary: LocalizedText; source: WhySource; result: LocalizedText;
}
export interface WhyPlan {
  planId: string; version: number; createdAt: string;
  aiSummary: LocalizedText | null; // written by the local LLM in the AI phase; null until then
  /** Decisions: all, from the books, from a standard formula. Rules (each counted once): the same. */
  total: number; backed: number; formulas: number; safety: number;
  rules: { total: number; fromBooks: number; formulas: number; safety: number };
  groups: { id: WhyGroupId; decisions: WhyDecision[] }[];
}

/** One weekly check-in question (data/checkin_questions.yaml): the screens show its wording and use its ranges. */
export interface CheckInQuestion {
  id: string; step: string; type: string; text: LocalizedText; required: boolean;
  min?: number; max?: number; maxFrom?: string; stepSize?: number; options?: string[]; maxLength?: number; trendOptions?: string[];
}
export interface CheckInQuestions { steps: string[]; questions: CheckInQuestion[] }

// ── Recovery mode (slice 1: path A, lumbar microdiscectomy, stages R0–R2) — mirrors backend/app/schemas/recovery.py ──
export type RecoveryStage = 'R0' | 'R1' | 'R2' | 'R3' | 'R4';
export type RecoveryHold = 'urgent' | 'emergency';
export type RecoveryClearedBy = 'surgeon' | 'physio' | 'doctor';
export type RecoveryExclusion = 'fusion' | 'multi_level' | 'revision' | 'csf_leak' | 'infection' | 'prior_weakness';
/** The surgeon's limits form; every field optional (dates are YYYY-MM-DD). */
export interface RecoveryLimits {
  maxLiftKg?: number; noBendingUntil?: string; noTwistingUntil?: string; maxSittingMin?: number; noDrivingUntil?: string;
  noSwimmingUntil?: string; walkingMinPerDay?: number; physioExercisesGiven?: boolean;
}
export interface RecoveryStageChange { from: RecoveryStage; to: RecoveryStage; why: string; clearedBy: RecoveryClearedBy | null; at: string }
export interface Recovery {
  id: string; injuryId: string; protocol: 'lumbar_microdiscectomy' | 'generic'; path: 'A' | 'B'; kind: 'surgery' | 'injury';
  startDate: ISODate; stage: RecoveryStage; stageSince: ISODate; status: 'planned' | 'active' | 'finished';
  limits: RecoveryLimits; hold: RecoveryHold | null;
  stageName: LocalizedText; /** "Days 0–14": always shown with `messages.typical_label` */ typical: LocalizedText;
  /** 0 while an emergency hold is set. */
  walkingMinutes: number; allowed: LocalizedText[]; notYet: LocalizedText[];
  next: { stage: RecoveryStage | null; waitingFor: 'clearance' | 'hold' | 'coming_soon' | string };
  history: RecoveryStageChange[];
  /** The fixed wording (data/rules/recovery.yaml): shown exactly as given. */
  messages: { emergency: LocalizedText; urgent: LocalizedText; typical_label: LocalizedText; coming_soon: LocalizedText; exclusions: LocalizedText };
  /** The warning-sign questions that apply to this recovery, in order. */
  symptomQuestions: { id: string; text: LocalizedText }[];
  /** R0–R1 only: the healing-nutrition tip for the Nutrition screen. */
  nutritionTip: LocalizedText | null;
}
export interface RecoveryStartInput {
  injuryId: string; protocol: 'lumbar_microdiscectomy'; path: 'A'; kind: 'surgery'; startDate: ISODate; stage: RecoveryStage;
  limits: RecoveryLimits; exclusions: RecoveryExclusion[];
}
export interface SymptomResult { result: 'ok' | 'urgent' | 'emergency'; message: LocalizedText | null; hold: RecoveryHold | null }
