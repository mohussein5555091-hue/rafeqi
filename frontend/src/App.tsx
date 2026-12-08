import { RecoverySetup } from '@/screens/recovery/RecoverySetup';
import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { RequireAuth, useSession } from '@/data/session';
import { Login, SignUp, ForgotPassword } from '@/screens/auth/AuthScreens';
import { Onboarding, OnboardingStart, SwitchToFull } from '@/screens/onboarding/Onboarding';
import { PlanModeScreen } from '@/screens/plan/PlanMode';
import { PlanGenerating, PlanReady } from '@/screens/onboarding/PlanScreens';
import { WhyPlan } from '@/screens/plan/WhyPlan';
import { Dashboard } from '@/screens/home/Dashboard';
import { WorkoutPlan, Session, ExerciseDetail, WorkoutLogger } from '@/screens/workouts/WorkoutScreens';
import { NutritionPlan, NutritionDay, RecipeDetail, Groceries, Pantry } from '@/screens/nutrition/NutritionScreens';
import { Injuries, InjuryDetail, InjuryEdit, InjuryWarning } from '@/screens/injuries/InjuryScreens';
import { CheckIn } from '@/screens/checkin/CheckIn';
import { WeeklyReview, ReviewHistory, Progress, Profile, ProfileEquipment, ProfileProgram, SendFeedback, ChangePassword } from '@/screens/review/ReviewAndProgress';
import { ProfileFocus } from '@/screens/focus/FocusScreens';

// Development only: Vite turns import.meta.env.DEV into false in production builds, so this page isn't shipped.
const DevMealArt = import.meta.env.DEV ? lazy(() => import('@/screens/dev/DevMealArt')) : null;

const auth = (el: JSX.Element) => <RequireAuth>{el}</RequireAuth>;

/** The workout pages: nutrition only has no workout plan, so they lead Home. */
function TrainingOnly({ children }: { children: JSX.Element }) {
  const { user } = useSession();
  return user?.planMode === 'nutrition' ? <Navigate to="/" replace /> : children;
}
const training = (el: JSX.Element) => auth(<TrainingOnly>{el}</TrainingOnly>);

/** Route table — see README for the screen ↔ data map. No chat route by design. */
export function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<SignUp />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />

      <Route path="/onboarding/generating" element={auth(<PlanGenerating />)} />
      <Route path="/onboarding/:step" element={auth(<Onboarding />)} />
      <Route path="/onboarding" element={auth(<OnboardingStart />)} />
      <Route path="/plan-ready" element={auth(<PlanReady />)} />
      <Route path="/plan/why" element={auth(<WhyPlan />)} />

      <Route path="/" element={auth(<Dashboard />)} />
      <Route path="/workouts" element={training(<WorkoutPlan />)} />
      <Route path="/workouts/:id" element={training(<Session />)} />
      <Route path="/workouts/:id/log" element={training(<WorkoutLogger />)} />
      <Route path="/exercises/:id" element={auth(<ExerciseDetail />)} />

      <Route path="/nutrition" element={auth(<NutritionPlan />)} />
      <Route path="/nutrition/day/:date" element={auth(<NutritionDay />)} />
      <Route path="/nutrition/recipes/:id" element={auth(<RecipeDetail />)} />
      <Route path="/groceries" element={auth(<Groceries />)} />
      <Route path="/groceries/pantry" element={auth(<Pantry />)} />

      <Route path="/injuries" element={auth(<Injuries />)} />
      <Route path="/injuries/new" element={auth(<InjuryEdit />)} />
      <Route path="/injuries/:id" element={auth(<InjuryDetail />)} />
      <Route path="/injuries/:id/edit" element={auth(<InjuryEdit />)} />
      <Route path="/injuries/:id/recovery" element={auth(<RecoverySetup />)} />
      <Route path="/injuries/:id/warning" element={auth(<InjuryWarning />)} />

      <Route path="/check-in/:step" element={auth(<CheckIn />)} />
      <Route path="/check-in" element={<Navigate to="/check-in/body" replace />} />
      <Route path="/reviews" element={auth(<ReviewHistory />)} />
      <Route path="/reviews/:id" element={auth(<WeeklyReview />)} />

      <Route path="/progress" element={auth(<Progress />)} />
      <Route path="/profile" element={auth(<Profile />)} />
      <Route path="/profile/password" element={auth(<ChangePassword />)} />
      <Route path="/profile/program" element={training(<ProfileProgram />)} />
      <Route path="/profile/equipment" element={training(<ProfileEquipment />)} />
      <Route path="/profile/focus" element={training(<ProfileFocus />)} />
      <Route path="/profile/feedback" element={auth(<SendFeedback />)} />
      <Route path="/profile/plan-mode" element={auth(<PlanModeScreen />)} />
      <Route path="/profile/plan-mode/full/:step" element={auth(<SwitchToFull />)} />

      {DevMealArt && <Route path="/dev/meal-art" element={<Suspense fallback={null}><DevMealArt /></Suspense>} />}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
