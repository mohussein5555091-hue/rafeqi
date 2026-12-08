import { MealArt, MEAL_FAMILIES } from '@/components/MealArt';

/** Development-only page (/dev/meal-art): every dish family once, to check the drawings in light and dark mode. */
export default function DevMealArt() {
  return (
    <main className="grid grid-cols-[repeat(auto-fill,minmax(120px,1fr))] gap-4 p-6">
      {MEAL_FAMILIES.map((k) => (
        <figure key={k} className="m-0 flex flex-col items-center gap-1 text-xs text-neutral-700">
          <div className="h-28 w-28"><MealArt kind={k} /></div>
          <figcaption>{k}</figcaption>
        </figure>
      ))}
    </main>
  );
}
