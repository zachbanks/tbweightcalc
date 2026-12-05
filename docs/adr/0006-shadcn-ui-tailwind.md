# shadcn/ui and Tailwind as the design system

The web app must be easy and enjoyable to use, mostly one-handed on a phone
in the gym. We use shadcn/ui components on Tailwind CSS, with lucide icons.
shadcn/ui is built on Radix, so keyboard use, focus and screen readers work
out of the box. Its components are copied into the repo, so we own and can
restyle every one.

Every UI ticket meets the same bar: built with this design system; works
one-handed at phone size (tap targets 44 px or larger, numeric keypad on
weight inputs); light and dark mode, following the system setting.

## Considered Options

- Mantine. Solid and complete, but hard to make look like our own app.
- MUI. Rejected: the Material look, and a heavier bundle.
- Plain Tailwind without a component kit. Rejected: we would rebuild
  dialogs, drawers, tabs and toasts, and their accessibility, by hand.
