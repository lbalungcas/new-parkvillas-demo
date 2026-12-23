// The page's few icons, drawn in one line weight.
import type { SVGProps } from 'react';
const base: SVGProps<SVGSVGElement> = { width: 18, height: 18, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 1.7, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true };
const PATHS = {
  arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
  close: <path d="M6 6l12 12M18 6L6 18" />,
  down: <path d="M6 9.5l6 6 6-6" />,
  plus: <path d="M12 6v12M6 12h12" />,
  minus: <path d="M6 12h12" />,
  sun: <><circle cx="12" cy="12" r="4.1" fill="currentColor" stroke="none" /><path d="M12 2.8v2.4M12 18.8v2.4M2.8 12h2.4M18.8 12h2.4M5.5 5.5l1.7 1.7M16.8 16.8l1.7 1.7M5.5 18.5l1.7-1.7M16.8 7.2l1.7-1.7" /></>,
  moon: <path d="M20 14.2A8.2 8.2 0 0 1 9.8 4a8.2 8.2 0 1 0 10.2 10.2z" fill="currentColor" stroke="none" />,
  left: <path d="M14.5 6l-6 6 6 6" />,
  right: <path d="M9.5 6l6 6-6 6" />,
  full: <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />,
  shrink: <path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5" />,
  copy: <><rect x="8.5" y="8.5" width="11" height="11" rx="2.4" /><path d="M15.5 8.5V6.4A1.9 1.9 0 0 0 13.6 4.500H6.400A1.900 1.900 0 0 0 4.500 6.400v7.200a1.900 1.900 0 0 0 1.900 1.900h2.100" /></>,
  check: <path d="M5 12.8l4.6 4.6L19.500 7.500" />,
  tower: <path d="M7.500 21V5.500c3-1.900 6 1.600 9-.4V21M7.500 10c3-1.900 6 1.600 9-.4M7.500 14.500c3-1.900 6 1.600 9-.4M4 21h16" />,
  door: <path d="M6 21V4.500h9V21M15 7h3v14M3.500 21h17M12 12.500v1.200" />,
  pool: <path d="M3 17c2 0 2-1.300 4-1.300S9 17 11 17s2-1.300 4-1.300S17 17 19 17M3 20.600c2 0 2-1.300 4-1.300s2 1.300 4 1.300 2-1.300 4-1.300 2 1.300 4 1.300M8 13V6.200a2.200 2.200 0 0 1 4.400 0M16 13V6.200a2.200 2.200 0 0 1 3.600-1.700M8 10h8" />,
  bed: <path d="M3.500 19v-6.500h17V19M3.500 16.500h17M5.500 12.500V7h13v5.500M9 12.500v-2.300h6v2.300" />,
  sofa: <path d="M5.500 11V8.400A2.400 2.400 0 0 1 7.900 6h8.200a2.400 2.400 0 0 1 2.400 2.400V11M3.500 12.800a1.700 1.700 0 0 1 3.400 0V14h10.200v-1.200a1.700 1.700 0 0 1 3.400 0V18h-17zM6 18v1.800M18 18v1.800" />,
  table: <path d="M3.500 9.500h17M6 9.500V19M18 9.500V19M8.500 6h7M12 6v3.500M9.500 19v-4.500h5V19" />,
  drop: <path d="M12 3.500c3.400 4 5.700 6.900 5.700 10.100a5.700 5.700 0 0 1-11.400 0C6.300 10.400 8.600 7.500 12 3.500zM9.200 14a2.900 2.900 0 0 0 2.600 2.900" />
} as const;
export type IconName = keyof typeof PATHS;
export function Icon({ name, size = 18, ...p }: { name: IconName; size?: number } & SVGProps<SVGSVGElement>) { return <svg {...base} width={size} height={size} {...p}>{PATHS[name]}</svg>; }
