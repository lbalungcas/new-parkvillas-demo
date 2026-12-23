// The few things to set for this site.

// Where "Book a viewing" goes. Nothing is made up here: until one of these is filled in, the button opens a small
// panel that says what is being asked for and lets the visitor copy it.
//   url: a booking page · email: the sales team's address · phone: with the country code, e.g. +63...
export const BOOKING: { url: string; email: string; phone: string } = { url: '', email: '', phone: '' };

// The plans, films and tower pictures (public/media), and the 360s (see vite.config.ts). A picture is asked for with the version of
// its folder, so that a browser that keeps it gets it anew once something in there was changed
declare const __MEDIA_BASE__: string, __MEDIA_V__: Record<string, string>, __PANO_BASE__: string;
const V = __MEDIA_V__;
export const media = (name: string) => { const v = V[name.slice(0, name.lastIndexOf('/') + 1)]; return __MEDIA_BASE__ + name + (v ? '?v=' + v : ''); };
export const PANOS: string = __PANO_BASE__;

// The slider: from early afternoon to after dark, in the 24 steps the plans were rendered in
export const HOURS = { from: 12 + 20 / 60, to: 18 + 45 / 60, steps: 24 };
