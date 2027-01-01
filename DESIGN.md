---
name: Flight Delay Classroom Briefing
description: Offline classroom presentation of flight-delay classification research.
colors:
  navy: "#142e46"
  blue: "#285e8b"
  orange: "#b84d13"
  orange-bright: "#e77832"
  orange-light: "#fff0e4"
  teal: "#22746c"
  paper: "#f7f9fb"
  white: "#fff"
  line: "#d8e1e8"
  muted: "#5b6e7e"
  blue-light: "#e8f0f7"
typography:
  display:
    fontFamily: "Barlow Condensed, sans-serif"
    fontSize: "clamp(64px, 6.6vw, 96px)"
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.015em"
  headline:
    fontFamily: "Barlow Condensed, sans-serif"
    fontSize: "clamp(38px, 4.2vw, 62px)"
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Barlow Condensed, sans-serif"
    fontSize: "clamp(30px, 3.3vw, 48px)"
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.015em"
  body:
    fontFamily: "Barlow, sans-serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "Barlow, sans-serif"
    fontSize: "13px"
    fontWeight: 500
    lineHeight: 1.3
  metric:
    fontFamily: "Barlow Condensed, sans-serif"
    fontSize: "66px"
    fontWeight: 600
    lineHeight: 1
rounded:
  code: "4px"
  select: "6px"
  chip: "7px"
  navigation: "8px"
  matrix: "10px"
  surface: "14px"
  circle: "50%"
spacing:
  micro: "4px"
  compact: "8px"
  small: "12px"
  medium: "16px"
  section: "20px"
  panel: "24px"
  rail: "32px"
  page-gutter: "clamp(24px, 3.4vw, 56px)"
components:
  icon-button:
    textColor: "{colors.navy}"
    rounded: "{rounded.circle}"
    padding: "8px"
    width: "38px"
    height: "38px"
  chip:
    textColor: "{colors.navy}"
    typography: "{typography.label}"
    rounded: "{rounded.chip}"
    padding: "7px 13px"
  chip-selected:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.white}"
    rounded: "{rounded.chip}"
    padding: "7px 13px"
  chip-selected-hover:
    backgroundColor: "{colors.blue}"
    textColor: "{colors.white}"
  select:
    backgroundColor: "{colors.white}"
    textColor: "{colors.navy}"
    rounded: "{rounded.select}"
    padding: "6px 28px 6px 9px"
  navigation-step:
    textColor: "{colors.navy}"
    rounded: "{rounded.navigation}"
    padding: "8px 11px"
  navigation-step-current:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.white}"
    rounded: "{rounded.navigation}"
  evolution-card:
    backgroundColor: "{colors.white}"
    textColor: "{colors.navy}"
    rounded: "{rounded.surface}"
    padding: "22px 21px 20px"
  matrix-cell:
    backgroundColor: "{colors.blue-light}"
    textColor: "{colors.navy}"
    rounded: "{rounded.matrix}"
    padding: "10px"
  matrix-cell-highlight:
    backgroundColor: "{colors.orange-light}"
    textColor: "{colors.orange}"
  chart-tooltip:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.white}"
    rounded: "{rounded.navigation}"
    padding: "12px 16px"
---

# Design System: Flight Delay Classroom Briefing

## Overview

**Creative North Star: "The Flight Research Briefing"**

This system records the shipped classroom presentation in `presentation/`. Its light ground, condensed headlines, precise numbers, and navy/orange diagrams make a research sequence readable while a presenter speaks. Local fonts and self-contained SVG graphics support offline use.

The approved timetable character appears in tabular numerals, departure-time markers, thin chart rules, and compact navigation. Large explanatory figures carry each message; short captions supply the population, units, and caveats. This document governs the presentation and related presentation revisions. It does not establish the identity of a future BI dashboard. Presenter notes remain in `PRESENTER-NOTES.md`.

**Key Characteristics:**

- Light paper, dark navy text, restrained blue and orange data roles.
- Condensed display lettering paired with clear proportional body text.
- Flat figures, fine dividers, and softly rounded controls.
- Visible selection, keyboard focus, and responsive chart layouts.
- Local assets, reduced-motion support, and a printable handout.

## Colors

The palette combines cool research-paper neutrals with a warm delay and decision accent. Frontmatter contains the normative primitives extracted from the stylesheet; the chart renderer mirrors these colors.

### Primary

- **Research Navy (`navy`):** headings, important values, active controls, and tooltip grounds.
- **Delay Orange (`orange`):** delay boundaries, emphasized findings, selected decision values, and focus treatment. Use this darker orange for orange text.
- **Signal Orange (`orange-bright`):** progress, range accents, and designated chart series.

### Secondary

- **Evidence Blue (`blue`):** comparison data, class-zero states, links, and hover on navy selections.
- **Calibration Teal (`teal`):** a separate chart series and feature-family segment where an additional distinction is needed.

### Neutral

- **Paper (`paper`):** continuous page and navigation ground.
- **White (`white`):** inset explanatory surfaces and reversed text.
- **Rule (`line`):** chart guides, borders, separators, and range tracks.
- **Muted Ink (`muted`):** captions, supporting labels, and contextual prose.
- **Blue Wash (`blue-light`):** class-zero, default matrix cells, and hover backgrounds.
- **Orange Wash (`orange-light`):** class-one and highlighted decision cells.

### Named Rules

**The State Pair Rule.** Pair a color change with an explicit class, value, label, or selected-state attribute. The departure example states class 0 or 1; controls expose their state independently of hue.

## Typography

**Display Font:** Barlow Condensed, with sans-serif fallback.
**Body Font:** Barlow, with sans-serif fallback.
**Label/Mono Font:** Barlow for labels; Consolas, monospace for source field names and code.

**Character:** The narrow display face creates strong classroom headlines and compact numerical readouts. Barlow keeps captions, controls, and explanations legible. The loaded local files provide Barlow weights 400–700 and Barlow Condensed weights 500–700; no network font dependency is required.

### Hierarchy

- **Display:** the frontmatter display role is the base title ramp. Projector-height rules and tablet/mobile overrides adjust the actual title; the narrow phone title is 64px.
- **Headline:** section headings use the headline role. Desktop test and short-projector layouts apply explicit smaller sizes to fit the data figure.
- **Title:** the title role supports rail and explanatory subheads, with component-specific overrides where needed.
- **Body:** the base role applies on wide screens; below 1100px the body becomes 16px. Introductory prose is larger, while chart captions and explanations use their own compact roles.
- **Label:** the label role describes the normal chip. Tabs use 15px/500 before responsive overrides. Navigation labels are 12px after the final cascade; supporting numbers and several compact data labels are 11px.
- **Metric:** the metric role anchors large raw totals and departure results. Other metrics use component-specific condensed sizes rather than a uniform oversized number.

### Named Rules

**The Numerical Discipline Rule.** Keep tabular numerals on body and SVG text. Preserve Indonesian numeric formatting, visible units, and an explicit label beside significant values.

**The Screen Label Rule.** Visible SVG labels have a minimum rendered size of 12 screen pixels. Determine their effective scale from the screen transformation matrix after mounting and after local fonts load; enlarge undersized labels rather than relying on viewBox font units alone. Reposition untransformed labels using measured bounds and viewBox insets of 3 horizontal units and 2 vertical units.

## Layout

The main surface and bottom dock share a centered maximum width of 1600px; the header allows 1700px. The fluid page gutter is a frontmatter spacing token. The header is 70px high, the dock 78px, and the progress track 4px in the base desktop layout. Slides reserve viewport height while allowing content to grow.

Wide layouts pair a figure with a narrower explanation rail. The common chart split is `minmax(0, 1.75fr) minmax(250px, 1fr)` with a 5% gap; the introduction uses a near-even split. A thin left rule and inner rail padding separate evidence from explanation. Small gaps group controls; larger gaps distinguish figure, caption, and interpretation. Supporting prose is constrained where useful: rail text is generally around 30ch and heading context around 36ch.

At widths of 1100px and below, typography and density tighten. At 800px and below, gutters become 24px and the dock scrolls horizontally. At 580px and below, gutters become 20px; main chart/rail layouts become one column, rail dividers move to the top, feature and population flows stack vertically, and metric strips wrap. Tabs also scroll horizontally. The final CSS cascade preserves readable navigation and compact data labels after earlier mobile rules.

At desktop widths of at least 1000px, non-intro sections center their figure groups and cap chart height. A viewport height of 760px or less introduces a denser projector treatment. Preserve these final overrides when adding presentation content; copying a base rule alone does not describe the shipped layout.

The print layout uses A4 landscape with 10mm page margins. All eight sections print, including sections hidden during presenting, at 184mm slide height with page breaks. Header, dock, progress, tooltips, and toast are hidden. Charts render before printing; the currently selected local tab is printed for each section.

## Elevation & Depth

Figures, cards, navigation, and matrix cells remain flat. Ground changes, fine borders, and white inset surfaces convey grouping. Shadows are reserved for transient overlays.

### Shadow Vocabulary

- **Shortcut popover:** `0 12px 40px #142e4626`; separates keyboard help from the current slide.
- **Chart tooltip:** `0 6px 24px #142e4620`; lifts a floating data explanation.

### Named Rules

**The Flat Figure Rule.** Keep persistent analytical surfaces flat. Retain overlay shadows for floating help and data explanations.

## Shapes

Soft rectangles organize the content: surface corners are the largest reused radius; chips, selections, code, and matrix cells use the smaller frontmatter roles. Icon controls are circular. Thin one-pixel rules separate chart rails, tabs, navigation, and fact rows. SVG bars use small rounded ends where present; timelines and axis rules remain crisp. Use inline SVG line icons, including aircraft, clock, arrows, print, and fullscreen symbols.

## Components

### Buttons

Compact, quiet controls keep the figure prominent. Icon buttons use a transparent background, a fine border, and the circular shape token; their desktop footprint shrinks with responsive layouts. Hover uses Blue Wash. Disabled navigation controls have 0.3 opacity and a default cursor. Text actions use orange text with an orange bottom rule and switch to navy on hover.

Focus-visible treatment for buttons, links, summary, ranges, select, and generic focusable elements is a 3px Delay Orange outline with a 5px offset. Keep the skip link available on focus.

### Chips

Default chips have a transparent fill and fine border. Selected chips reverse to white on navy and expose `aria-pressed`; hover on a selected chip moves to Evidence Blue. Controls wrap naturally and compact on small screens. Preserve the label alongside selection color.

### Cards / Containers

Feature-evolution cards use White, a fine border, the surface radius, and the extracted evolution-card padding. They are explanatory steps rather than elevated panels. On phones they become short two-column rows within a vertical sequence. Matrix cells use Blue Wash, condensed counts, and a smaller radius; highlighted cells use Orange Wash and Delay Orange. Cell labels identify outcomes independently of color.

### Inputs / Fields

Ranges pair a visible label with a current output. The departure range changes an explicitly illustrative departure time and class; the threshold range selects stored validation candidates and updates linked metrics. Range accents use Signal Orange and a thin neutral track. The feature select uses a white ground, fine border, compact shape, and the shared focus outline.

### Navigation

The sticky bottom dock exposes all eight numbered sections, previous/next controls, and position. The current section uses navy with white text and `aria-current="step"`; selected hover uses blue. On narrower screens the section strip scrolls, and the current item is brought into view. Arrow keys/Page Up/Page Down, digits 1–8, Home/End, and swipe gestures navigate; controls retain their own input behavior. Fullscreen is available from the header and the F shortcut.

Local tabs use muted text and a bottom rule. Selection uses navy text, heavier weight, and a 3px orange underline. Preserve tab/tabpanel relationships, roving tabindex, and Left/Right/Home/End keyboard behavior.

### Interactive charts

Self-contained SVG charts carry accessible titles, tabular numerals, labeled axes, and explicit units. Interactive marks expose accessible tooltip text and keyboard focus; focused SVG marks receive a 3px orange stroke rather than the outer HTML focus outline. Tooltips use navy, white text, compact padding, and a constrained floating width. Calibration points support click and Enter/Space detail selection. Resize redraws the active figure; the mobile missing-values view becomes a labeled horizontal list. SVG label fitting runs on each mount and again after fonts are ready, preserving the Screen Label Rule across responsive chart scaling. Transformed labels receive the size floor but retain their authored positions. Responsive line breaks in nearby prose retain explicit whitespace when hidden.

Keep the threshold scrubber tied to validation snapshots. Held-out test charts switch among stored methods while preserving their recorded results. Do not present an illustrative control as a live flight prediction.

### Motion

The intro alone uses the final slide entrance: a short 9px upward reveal with opacity change over 0.55s. Local panels fade over 0.25s. Button and select color changes use 0.18s, matrix background changes 0.3s, and progress width 0.4s. The shared entrance/progress easing is recorded in the sidecar. Reduced-motion preference disables animations and transitions and restores automatic scrolling.

## Do's and Don'ts

### Do:

- **Do** use the local Barlow fonts, tabular numerals, and descriptive data labels.
- **Do** keep a visible selected state and orange keyboard focus across controls and chart marks.
- **Do** preserve the narrow-screen stacking, scrolling navigation, reduced-motion treatment, and print handout.
- **Do** show chart units, populations, and the distinction between illustration, validation, and test.

### Don't:

- **Don't** use color as the only carrier of class or selection.
- **Don't** add card shadows to the flat analytical figures.
- **Don't** require a CDN, live model, or backend to render this presentation.
- **Don't** extend this presentation's visual contract to the future BI dashboard without a separate design decision.
