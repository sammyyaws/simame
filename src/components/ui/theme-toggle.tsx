"use client";

import { LuMoon, LuSun } from "react-icons/lu";

import { text } from "@/content";
import { toggleTheme, useTheme } from "@/lib/theme";

export function ThemeToggle() {
  const theme = useTheme();
  const label = theme === "dark" ? text.nav.toLight : text.nav.toDark;
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={toggleTheme}
      className="grid size-11 place-items-center rounded-lg text-xl hover:bg-surface-muted"
    >
      <LuMoon aria-hidden className="dark:hidden" />
      <LuSun aria-hidden className="hidden dark:block" />
    </button>
  );
}
