# Task: rig-iq announcement on rigplane.com

You maintain the rigplane.com website. Add an announcement for **rig-iq**, a new hardware product in the RigPlane family, plus a full description page, and wire them to a short demand survey. The goal is to validate demand before any inventory is bought, so the page is honest about status ("in development"), not a sales page.

Owner: Sergey Morozik, KN4KYD (MSMSoft Technologies Consulting Inc.). Do not publish to production without his approval: open a PR or a preview and send him the link.

## Source material (on Sergey's MacBook Pro, repo `~/Projects/rig-iq`, branch `main`)

- `docs/public/rig-iq-overview-en.md` — the full English description (the "colleagues document"). Use it as the content of the description page. Sections: what it is, how it works, product line, main board, Lite receiver, preliminary specs, software / RigStation, status, license and questions.
- `docs/public/rig-iq-block-diagram-en.png` — block diagram (1344 × 844, 2× scale) referenced by the Markdown. Use it on both pages.
- `docs/public/rig-iq-overview-ru.md` and `rig-iq-block-diagram-ru.png` — Russian version, only if the site has a Russian section; otherwise ignore.
- Live editable versions (reference only, not for embedding): EN https://claude.ai/artifact/917FnncJoyfrDD3rTy59SA, RU https://claude.ai/artifact/4Wy8fgviAdQ3FruXnkcd5N.

If the repo is not available to you, ask Sergey to copy the `docs/public/` folder to you.

## What to build

### 1. Announcement (news post or a "Coming soon" product page), short

Title idea: "rig-iq: a panadapter for radios without USB panorama — in development".

Content (keep it to one screen plus the diagram):
- One paragraph: rig-iq sits in the coax between the transceiver and the antenna; it gives a live panorama/waterfall to radios that cannot stream one over USB; no radio modification, no PTT cable; it detects transmit from RF and protects the SDR (also when unpowered).
- The block diagram image.
- The product line table: Switch (use your own SDR), Lite (built-in receiver, about ±107 kHz, i.e. about 214 kHz of screen, HF + 6 m), Lite-Wide (about ±500 kHz, about 1 MHz of screen, like the IC-7300 scope). One main board, the receiver is a plug-in daughterboard, so users can upgrade Switch → Lite → Lite-Wide.
- Main-board variants: HF; VHF/UHF (2 m, 70 cm); dual band with 4 jacks (FTX-1, FT-991 class); dual band 1 jack (IC-705 class). SMA on every RF port.
- Status line: first HF prototype built and measured; dual-band revision with receiver in design; no prices or dates yet.
- **Primary call to action: "Help us decide what to build — 2-minute survey"** (button, above the fold and again at the end).
- Secondary: "Read the full description" (link to page 2) and "Get notified" (newsletter/e-mail signup if the site has one).
- Note: open hardware — CERN-OHL-S-2.0 for hardware, MIT for firmware; full sources at release.
- Link to RigStation / RigPlane Pro pages: rig-iq integrates with RigStation (the panorama shows like the radio's built-in scope; click-to-tune over CAT).

### 2. Full description page

Render `rig-iq-overview-en.md` as a page with the diagram. Edits for a public page:
- Replace the byline with "Sergey Morozik, KN4KYD · December 2026 · early draft".
- In the last section, keep the license paragraph, replace the "We would especially like to hear" list with the survey button (the questions now live in the survey), keep the contact line (use the site's contact method, not a personal e-mail, unless Sergey says otherwise).
- In the specs table, where spans are shown as "±107 kHz / ±500 kHz", add the screen width in brackets: "±107 kHz (≈214 kHz screen) / ±500 kHz (≈1 MHz screen)". Hams read "±100 kHz" as "100 kHz total" otherwise.
- Keep the "preliminary / simulation / measured on rev 0.6" source column: honesty about what is measured builds trust.
- Optional, Sergey's call: the microcontroller part number and internal details can stay; nothing in the document is confidential.

### 3. Survey (Google Forms or Tally, free; or the site's own form if it has a backend)

If you cannot create the form, leave a clearly marked placeholder `SURVEY_URL` and give Sergey the question list below so he creates it. 8–10 questions, 2–3 minutes, English:

1. Which transceiver(s) do you use? (free text)
2. Does it have a panorama/scope, and can you see it on a computer over USB? (yes, over USB / scope on the radio only / no panorama)
3. How do you get a panorama today? (none / built-in scope / SDR next to the radio / IF tap / other)
4. How interesting is a device like rig-iq to you? (1–5)
5. Which version would you buy? (Switch for my own SDR / Lite with built-in receiver ±100 kHz / Lite-Wide ±500 kHz / none)
6. Price (short Van Westendorp), for the version you picked, in USD: at what price would it be so cheap you'd doubt the quality? a bargain? getting expensive? too expensive to consider?
7. Do you need 2 m and 70 cm, or are HF and 6 m enough?
8. Connectors: are SMA jacks fine, or do you need SO-239 for HF?
9. Which software do you use for a panorama? (HDSDR, SDR++, SDR Console, SDRuno, SDRconnect, N1MM/other, RigStation, other)
10. E-mail if you want to hear about pre-orders (optional).

Question 10 is the real signal: count the e-mails, not only the replies. Target: about 300 replies; 80–100+ e-mails means pre-orders are worth opening. Store answers in a spreadsheet Sergey owns. Add a one-line privacy note: e-mails are used only for rig-iq news, no sharing.

## Where the announcement will be promoted (for context; Sergey posts himself from his own account and callsign)

Reddit r/amateurradio, r/HamRadio, r/RTLSDR, r/sdr; QRZ.com forums (Ham Radio Gear, Homebrew); groups.io groups of owners of radios without USB panorama (FT-891, FT-450D, TS-590, IC-718 …) and SoftRock, HDSDR and IC-705 groups; Facebook groups of the same radios; eHam; Discord ham servers; local clubs and Orlando HamCation (February) with a QR code. So: the announcement URL must be short and stable, the page must look good on a phone, load fast, and show the survey button without scrolling. Add Open Graph tags (title, one-line description, the diagram as og:image) so the link previews well in Reddit, Facebook and Discord. If the site has analytics, add UTM-friendly tracking so Sergey can see which channel brings survey clicks; no invasive trackers.

## Tone and constraints

- Factual and modest; it is an early project. No prices, no ship dates, no "pre-order now". No claims beyond the document (all non-measured numbers are simulation or design targets).
- English. Units with spaces (100 W, 1.8–54 MHz). Keep "rig-iq" lowercase.
- Do not change other site content beyond adding links/menu entries for the new pages.

## Deliverables

1. Announcement page/post and the full description page (draft/preview or PR).
2. Survey created (or the `SURVEY_URL` placeholder plus the question list for Sergey).
3. A short note back to Sergey with the preview links, what you changed, and anything you need from him.
