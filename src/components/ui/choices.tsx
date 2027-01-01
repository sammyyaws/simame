import { cx } from "@/lib/cx";

/** A row of buttons where one is chosen, such as a filter. */
export function Choices<T extends string>({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: { value: T; label: string; detail?: string }[];
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap gap-2">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
          className={cx(
            "min-h-11 rounded-lg border px-4 py-1 text-left font-semibold",
            option.value === value
              ? "border-primary bg-primary text-on-primary"
              : "border-line-strong hover:bg-surface-muted",
          )}
        >
          {option.label}
          {option.detail && <span className="block text-sm font-normal">{option.detail}</span>}
        </button>
      ))}
    </div>
  );
}
