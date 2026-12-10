/**
 * The Apex Fit mark: a two-facet summit on a single 32-unit grid.
 *
 * The left facet is drawn in `currentColor`, so the mark takes its ink from
 * whatever text color the lockup already uses (near-black on the white
 * surfaces, white on the dark hero). The right facet is the brand orange,
 * which reads the same on either background. No gradients and no ids, so any
 * number of marks can sit on one page without clashing.
 *
 * The notch between the two facets keeps its shape down to 24px; below that
 * it still reads as a peak, which is what a browser tab shows.
 */
interface ApexMarkProps {
  size?: number;
  className?: string;
  /** Accessible name. Omit inside a lockup that already names the brand. */
  title?: string;
}

export default function ApexMark({ size = 28, className = '', title }: ApexMarkProps) {
  return (
    <svg
      viewBox="0 0 32 32"
      width={size}
      height={size}
      className={`shrink-0 ${className}`.trim()}
      role={title ? 'img' : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
      focusable="false"
    >
      {title ? <title>{title}</title> : null}
      <path d="M16 5 4 26.5h8L16 19.4Z" fill="currentColor" />
      <path d="M16 5 28 26.5h-8L16 19.4Z" fill="var(--brand-orange, #F0531B)" />
    </svg>
  );
}
