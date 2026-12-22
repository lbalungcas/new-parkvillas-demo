// The few things to set for this site.

// Where "Book a viewing" goes. Nothing is made up here: until one of these is filled in, the button opens a small
// panel that says what is being asked for and lets the visitor copy it.
//   url: a booking page · email: the sales team's address · phone: with the country code, e.g. +63...
export const BOOKING: { url: string; email: string; phone: string } = { url: '', email: '', phone: '' };

// The plans, films and tower pictures (public/media), and the 360s (see vite.config.ts)
declare const __MEDIA_BASE__: string, __PANO_BASE__: string;
export const MEDIA: string = __MEDIA_BASE__;
export const PANOS: string = __PANO_BASE__;

// The slider: from early afternoon to after dark, in the 24 steps the plans were rendered in
export const HOURS = { from: 12 + 20 / 60, to: 18 + 45 / 60, steps: 24 };
