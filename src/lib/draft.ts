/** Keeps a half-finished form for this tab, for example while someone signs in. */
export function saveDraft(key: string, values: unknown) {
  try {
    sessionStorage.setItem(key, JSON.stringify(values));
  } catch {
    // Without storage the form simply starts empty.
  }
}

/** Read once: a draft is removed as soon as it is used. */
export function takeDraft<T>(key: string): T | null {
  try {
    const stored = sessionStorage.getItem(key);
    sessionStorage.removeItem(key);
    return stored ? (JSON.parse(stored) as T) : null;
  } catch {
    return null;
  }
}
