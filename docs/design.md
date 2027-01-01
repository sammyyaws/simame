# Design and text

## Colours

Every colour is a variable at the top of `src/app/globals.css`, once for light mode and once for dark mode. To change a colour, change it there.

| Name | Use it for |
|---|---|
| `page`, `surface`, `surface-muted` | Backgrounds: the page, panels, and quieter areas |
| `ink`, `ink-muted` | Text, and less important text |
| `line`, `line-strong` | Dividers, and the edges of inputs |
| `primary`, `on-primary` | Buttons and links, and text on top of them |
| `peg`, `on-peg` | The yellow accent |
| `success`, `warning`, `danger`, each with `-soft` | Messages and their backgrounds |
| `garment-1` to `garment-4` | Clothes on the washing line |

Use them as classes, such as `bg-surface` or `text-ink-muted`. Tailwind's own colours are removed, so `bg-blue-500` does nothing. The browser tab icon, `src/app/icon.svg`, is the one place with its own colours.

Keep text at a contrast of at least 4.5 to 1 against its background, in both modes.

## Light and dark mode

The page follows the device until someone uses the switch. `src/lib/theme-script.ts` sets the mode before the page is drawn, so it never flashes.

## Components

Look in `src/components/` before making something new.

| For | Use |
|---|---|
| A button, or a link that looks like one | `Button`, `ButtonLink` |
| A button that saves something | `ActionButton`: shows progress, success and errors by itself |
| A choice between a few options | `Choices` |
| A list | `RowList` with `LinkRow` |
| A label and a value | `ValueRow` |
| Something less common, kept out of the way | `Disclosure` |
| A message | `Alert`, `Badge` |
| A photo from the camera | `PhotoButton`: makes the photo smaller before sending |
| A form | `AppForm` with the fields in `components/forms/` |
| A point on a map | `LocationFields` |

## Text and languages

All words on screen are in `src/content/en/`: `base.ts` for shared text, `customer.ts` for customers and riders, `staff.ts` for laundries and administrators.

To add a language, copy the folder, translate the values, and choose between them in `src/content/index.ts`. TypeScript reports any text that is missing.

Values in braces are filled in by `fill`: `fill("Order {code}", { code })`.
