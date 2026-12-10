---
argument-hint: [job description URL or text] (optional, for tailored CV)
description: Generate a styled PDF of the CV in the site's house look (Riso Ink)
allowed-tools: Read, Skill, WebFetch
---

Generate a PDF version of the user's CV in the house world, Riso Ink: the look of the About page that links to the PDF. `cv/generate.py` is the reference implementation of this design for the generic CV; a tailored CV must look the same. Uses native PDF creation via `document-skills:pdf` — no HTML-to-PDF conversion.

## Arguments

`$ARGUMENTS` controls the mode:

- **Empty** → Generic CV PDF for the About page. Uses `cv.md` as-is.
- **Text or URL** → Tailored CV PDF for a specific job description.

If `$ARGUMENTS` starts with `http`, fetch the job description via WebFetch first. Otherwise treat it as inline JD text.

## Step 1: Read inputs

Read these files in parallel:

1. `content/cv.md` — the CV content (required; abort if missing)
2. `config/site.yaml` — site identity (name, LinkedIn, GitHub, site URL, etc.)

If in **tailored mode**, also read:
3. `style/profile.md` — voice profile (if exists, for tone reference)
4. The job description (fetched from URL or from `$ARGUMENTS` text)

## Step 2: Prepare CV content

### Generic mode (no arguments)

Parse `cv.md` into sections: header (pre-`##`), Summary, Experience, Education, Top Skills/Skills, Languages, Certifications. Use the content as-is.

**Skip About-only sections.** `cv.md` also contains narrative sections used by the website's About page — `## Hero`, `## Thesis`, `## Building`, `## Open To`. These must NEVER appear in the printed CV. Drop them when preparing PDF content.

**Experience grouping.** Roles with 2+ bullets render as detailed entries under the `EXPERIENCE` section. Roles with a single bullet render compactly under an `EARLIER CAREER` section. The user controls grouping by adjusting bullet count in `cv.md`.

**`[badges]` lines** under each Experience role are for the website's About page only — drop them when rendering the PDF.

### Tailored mode (JD provided)

1. Parse the job description for: key requirements, valued skills, technologies, seniority signals, company name
2. Parse `cv.md` into sections (skip About-only sections as above)
3. **Reframe** the CV to emphasize fit for this role:
   - Rewrite Summary to target the role (2-3 sentences)
   - Reorder experience bullets to lead with most relevant
   - Add/emphasize skills that match JD requirements
   - Adjust role descriptions to highlight transferable experience
4. **Maintain factual integrity** — reframe and emphasize, never fabricate
5. Extract a company slug (lowercase, hyphenated) for the output filename

## Step 3: Generate PDF natively

Invoke the `document-skills:pdf` skill via `Skill("document-skills:pdf")` to create the PDF.

Pass the prepared CV content and the complete design specification below. The PDF must be created natively — **no HTML, no browser rendering, no Playwright**.

### Design system — Riso Ink (print edition)

The colors are the house world's roles, `house:` in `config/worlds.yaml`. Read them from that file; the values below are the ones in use on 2026-12-10.

**Page setup:**
- A4 (210 × 297 mm)
- Margins: 15mm all sides
- Background: `#e7e9dd` (`ground`), a full page fill on every page
- Target: 1–2 pages maximum. Dense layout.

**Color palette:**

| Token | Hex | Usage |
|-------|------|-------|
| Ground | `#e7e9dd` | Page fill |
| Ink | `#141812` | Name, section titles, body text, bullets |
| Dim | `#454a3e` | Dates, locations, contact links, skills, compact role descriptions |
| Mustard (`rest`) | `#98802c` | Rules above section titles, the square mark, the offset behind the name. Never text |
| Line | ink at 20% on the ground (about `#bdbfb4`) | Hairlines between entries |

No blue, teal, cyan, or navy anywhere, except the Tribe AI chip.

**Brand chips.** Every company name below renders as a chip: a filled rectangle with a small corner radius (about 1.6pt), 2.4pt of fill left and right of the name, and the name in Inter SemiBold. Scan all text for these names. Never change a brand color without the owner's consent.

| Name | Fill | Text |
|------|------|------|
| BRIDGE IN | `#cc0000` | `#ffffff` |
| Tribe AI | `#65d9ee` | `#10414e` |
| Valispace | `#eeaf30` | `#2a1c00` |
| Altium | `#171719` | `#ffffff` |

**Typography:**

| Element | Font | Size | Color |
|---------|------|------|-------|
| Name | Archivo SemiExpanded Bold | 25pt | Ink, over a mustard copy offset 1.1pt right and down |
| Section titles | Archivo SemiExpanded Bold | 10pt, uppercase | Ink |
| Body text and bullets | Inter Regular | 9pt | Ink |
| Company names | Inter SemiBold | 9pt | Ink, or a brand chip |
| Dates, locations | JetBrains Mono | 8pt | Dim |
| Skills, languages, certifications | JetBrains Mono | 8pt | Dim |
| Contact links | JetBrains Mono | 7.5pt | Dim |

The fonts are in `cv/fonts/`. Fallbacks: Archivo → Helvetica Bold, Inter → Helvetica, JetBrains Mono → Courier.

Line height: 1.4 for body text, 1.35 for bullets.

**Layout rules:**

- **Header**: the name, then one line with the title and the location, then the contact links in mono, separated by ` · ` (middots). Include LinkedIn, GitHub, and the site URL from `site.yaml`.
- **Section titles**: a 1.1pt mustard rule across the content width, then below it a small mustard square and the title in uppercase ink.
- **Experience entries**: company name (a chip when it is one of the brands) followed by ` — ` (em-dash) and the role in Inter Regular, same line. Date range and location right-aligned in JetBrains Mono, dim. Bullets as a compact list below. A hairline between entries, never before a page break.
- **Earlier career**: the same header line with dates only, then one description in dim, indented.
- **Education**: one line in the format of an experience header.
- **Languages, Top Skills, Certifications**: one block of detail rows under a single mustard rule. Each row has its label at the left in uppercase Archivo and its items at the right in JetBrains Mono, separated by ` · `, with a hairline between rows.
- No images, no headshot, no page numbers.

**Page break rules:**
- Never break in the middle of an experience entry (company + role + all bullets stay together)
- If content exceeds one page, break between experience entries or between sections
- Prefer breaking before a section title rather than after one

### Output path

- Generic mode: `content/cv_joaofogoncalves.pdf`
- Tailored mode: `applications/{company-slug}/cv.pdf` (create the directory if missing — see the `applications/` tree under "Directory Structure" in CLAUDE.md)

## Step 4: Confirm completion

Tell the user:
- Which mode was used (generic or tailored)
- Output file path and size
- If tailored: which aspects were reframed for the target role
- If generic: remind them that `build.py` will copy `content/cv_joaofogoncalves.pdf` to `dist/about/` and the About page download link picks it up automatically
