import React, { useId } from 'react';
import './SwooshNavBar.css';

/**
 * Shared pill navbar with blue swoosh accents (landing style).
 * Pass left/right content as children; they sit in a space-between row.
 */
export default function SwooshNavBar({
  children,
  className = '',
  as: Comp = 'header',
  ...rest
}) {
  const rawId = useId().replace(/:/g, '');
  const id = `sn-${rawId}`;

  return (
    <Comp className={`swoosh-nav ${className}`.trim()} {...rest}>
      <div className="swoosh-nav-waves" aria-hidden="true">
        <svg
          className="swoosh-nav-wave swoosh-nav-wave--left"
          viewBox="0 0 220 88"
          preserveAspectRatio="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <linearGradient id={`${id}-l1`} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#60a5fa" />
              <stop offset="100%" stopColor="#2563eb" />
            </linearGradient>
            <linearGradient id={`${id}-l2`} x1="0" y1="1" x2="1" y2="0">
              <stop offset="0%" stopColor="#93c5fd" />
              <stop offset="100%" stopColor="#1d4ed8" />
            </linearGradient>
          </defs>
          <path fill={`url(#${id}-l1)`} opacity="0.9" d="M0 0H92C58 28 48 52 0 88V0Z" />
          <path fill={`url(#${id}-l2)`} opacity="0.75" d="M0 12C54 18 78 44 96 88H0V12Z" />
          <path fill="#bfdbfe" opacity="0.55" d="M0 40C40 48 62 68 78 88H0V40Z" />
        </svg>
        <svg
          className="swoosh-nav-wave swoosh-nav-wave--right"
          viewBox="0 0 280 88"
          preserveAspectRatio="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <linearGradient id={`${id}-r1`} x1="1" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#3b82f6" />
              <stop offset="100%" stopColor="#1e40af" />
            </linearGradient>
            <linearGradient id={`${id}-r2`} x1="1" y1="1" x2="0" y2="0">
              <stop offset="0%" stopColor="#60a5fa" />
              <stop offset="55%" stopColor="#2563eb" />
              <stop offset="100%" stopColor="#1d4ed8" />
            </linearGradient>
          </defs>
          <path fill={`url(#${id}-r1)`} d="M280 0C200 8 150 36 118 88H280V0Z" />
          <path fill={`url(#${id}-r2)`} opacity="0.88" d="M280 18C210 28 170 55 140 88H280V18Z" />
          <path fill="#93c5fd" opacity="0.65" d="M280 48C230 58 200 74 178 88H280V48Z" />
          <path
            fill="#dbeafe"
            opacity="0.45"
            d="M280 0C250 10 235 28 228 48C240 30 258 14 280 8V0Z"
          />
        </svg>
      </div>
      <div className="swoosh-nav-inner">{children}</div>
    </Comp>
  );
}
