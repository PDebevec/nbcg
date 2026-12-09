// When the page a navigation leads to is on screen. MainLayout's <Suspense>
// holds a page that awaits its first data, and keeps the previous one shown
// meanwhile; the router's scrollBehavior waits for this, so it does not move
// the old page to the top before the new one replaces it.

let pending = false;
let waiting: (() => void)[] = [];

/** <Suspense> started waiting for a new page */
export function pagePending(): void {
  pending = true;
}

/** <Suspense> shows the new page */
export function pageResolved(): void {
  pending = false;
  const done = waiting;
  waiting = [];
  done.forEach((resolve) => resolve());
}

/** Settles at once when no page is being waited for, else when it is shown */
export function whenPageReady(): Promise<void> {
  if (!pending) return Promise.resolve();
  return new Promise((resolve) => waiting.push(resolve));
}
