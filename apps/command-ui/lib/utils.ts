import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * shadcn/ui class-name helper.
 *
 * The SUPNUM UI currently styles with plain CSS variables, so this composes
 * utility classes without requiring a Tailwind build. It lets `npx shadcn add`
 * generate components that work with the existing design tokens.
 */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
