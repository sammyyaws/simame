import type { ReactNode } from "react";

/** Simple original shapes, drawn from the line down. Colours come from globals.css. */
const shapes: ReactNode[] = [
  // Shirt
  <path key="0" d="M24 4h10q6 7 12 0h10l18 14-10 14-8-6v48H24V26l-8 6L6 18z" />,
  // Trousers
  <path key="1" d="M20 4h40l6 74H46l-6-46-6 46H14z" />,
  // Dress
  <path key="2" d="M26 4h8q6 8 12 0h8l4 22-6 8 14 44H14l14-44-6-8z" />,
  // Towel, with stripes cut out
  <path key="3" fillRule="evenodd" d="M16 4h48v72H16zM16 56v4h48v-4zM16 64v4h48v-4z" />,
  // Smock
  <path key="4" d="M28 4h24l20 20-8 14-8-5 8 43H16l8-43-8 5-8-14z" />,
  // Shorts
  <path key="5" d="M18 4h44l6 46H44l-4-18-4 18H12z" />,
];

const fills = ["fill-garment-1", "fill-garment-2", "fill-garment-3", "fill-garment-4"];

export const Garment = ({ index, isColoured }: { index: number; isColoured: boolean }) => (
  <svg
    viewBox="0 0 80 80"
    aria-hidden
    className={`w-full ${isColoured ? fills[index % fills.length] : "fill-surface-muted stroke-line-strong"}`}
  >
    {shapes[index % shapes.length]}
  </svg>
);
