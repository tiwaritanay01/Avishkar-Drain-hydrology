---
name: presentation-builder
description: >-
  Builds, formats, designs, edits, and exports high-impact 16:9 presentations,
  React slide applications, and native PPTX decks for Smart India Hackathon
  (SIH), product proposals, technical pitches, and corporate presentations.
  Activate whenever the user asks to create, modify, restyle, or export a
  presentation, pitch deck, hackathon slide deck, or compile web slides into PPTX.
---

# Presentation Builder — Adaptive 16:9 Decks & PPTX Generator

## Mission

Create presentation decks that feel like they were designed for the specific problem statement—not decks that reuse the same six layouts with new words pasted into them.

**Keep the visual identity consistent; make the composition problem-specific.** Preserve the existing SIH/corporate theme, typography, colour palette, slide shell, footer, and export pipeline when they are already approved. Do not mistake consistency of visual identity for repetition of layout. Each new problem statement requires a fresh content model, a new slide-by-slide visual plan, and components selected to explain that problem's actual actors, records, decisions, workflows, and outcomes.

The presentation must communicate the solution visually. Use meaningful, topic-specific, action-oriented imagery where it helps the audience understand the real-world work. Do not generate logos, random abstract technology art, or decorative icons when the slide needs to show a person performing a task, a document being processed, or information moving through a workflow.

---

## 1. Core Principles — Non-Negotiable

### 1.1 Theme lock, not layout lock

Retain the approved design language unless the user asks for a restyle:
- 16:9 widescreen canvas at **1920 × 1080 px**.
- Existing SIH/corporate colours, background treatment, typography, visual tokens, slide shell, and footer.
- Existing header/footer positioning and established spacing rhythm.
- Existing React component conventions and PPTX export pipeline.

However:
- Do **not** force every problem statement into the same fixed arrangement of problem cards, workflow cards, USP cards, tech-stack boxes, KPI cards, stakeholder cards, and research tables.
- Do **not** copy the previous deck's slide composition merely because it already exists in the codebase.
- Reuse low-level primitives (spacing, typography, borders, shadows, badges, chart styles, arrows, and shell) freely. Reuse high-level slide compositions only when they genuinely fit the new content.
- Treat previous decks as visual references, not as content or layout templates.

### 1.2 Explain the system, not just name its features

For every important workflow, answer visually:
1. Who starts the action?
2. What information or physical/digital object enters the system?
3. What transformation, review, or decision occurs?
4. Who is responsible for that decision?
5. What record or state changes?
6. What happens next, including exceptions and escalation?

A sequence of feature labels is not a workflow. A workflow needs directional movement, actors, inputs, processing, decision points, outcomes, and ownership.

### 1.3 Evidence and honesty

- Never invent statistics, pilot results, adoption, integrations, approvals, regulatory requirements, partnerships, or deployment status.
- Label prototype data and mock screens as **illustrative** or **synthetic** where relevant.
- Distinguish proposed capability from implemented capability, and implemented capability from independently verified capability.
- If a value is not supplied or evidenced, present it as a KPI to be measured—not as an achieved result.
- Do not imply that a third-party system, bank, government database, or institution has granted API access unless the user has explicitly confirmed it.
- Do not invent citations. Use only supplied or verified sources.

---

## 2. Adaptive Workflow — Plan Before Building

Do not start by copying `Slide1Title.jsx` through `Slide6Research.jsx`. Start by understanding the problem statement and planning the visual story.

### Step 1 — Deconstruct the problem statement

Extract a concise problem model before writing slide copy or JSX:

| Dimension | Questions to answer |
|---|---|
| Users and actors | Who submits, reviews, verifies, approves, operates, or receives the outcome? |
| Core entities | What records, documents, assets, requests, events, or transactions are being managed? |
| Current pain | What is fragmented, delayed, duplicated, error-prone, invisible, or difficult to audit? |
| Lifecycle | What are the stages from initiation to closure? Are there loops, renewals, exceptions, or escalations? |
| Decisions | Which steps are automated, which require human scrutiny, and which require an authorized approval? |
| Data movement | What enters, where is it stored, who can see it, and what changes as the workflow progresses? |
| Constraints | What legal, financial, security, operational, integration, or infrastructure limits apply? |
| Evidence | What is implemented, tested, proposed, assumed, or still dependent on external authorization? |
| Evaluation | What scenarios and measurable indicators can prove the prototype works? |

Turn this into a **system narrative** in 5–8 sentences. This narrative is the source of truth for all slides and images.

### Step 2 — Create a slide composition map

Before writing components, make a table for the complete deck. For each slide specify:

- The single takeaway the evaluator should remember.
- The content that must be shown (not merely mentioned).
- The best visual relationship: sequence, hierarchy, comparison, lifecycle, ownership, architecture, evidence, or impact.
- A layout archetype selected from Section 4.
- The appropriate visual asset: generated scene, native diagram, chart, table, dashboard mock-up, or a combination.
- What makes this slide visually different from the previous slide.

A six-slide SIH deck should normally use at least **four distinct composition families**, with no identical high-level layout on consecutive slides. A card grid may be used when cards are the clearest representation, but do not use a card grid as the default answer to every content problem.

### Step 3 — Decide what should be an image and what should be a diagram

Use this decision rule:

- **Generated image:** shows a real-world person, task, environment, physical object, or action that is difficult to communicate with a simple icon. Examples: an officer reviewing a financial instrument, a clinician examining a patient, an operator coordinating a field response, or a technician inspecting equipment.
- **Native React/SVG diagram:** shows exact information flow, system architecture, sequence, decision logic, permissions, state transitions, or relationships that must be accurate and readable.
- **Chart:** shows supplied or generated-from-data quantitative evidence. Label synthetic or illustrative values clearly.
- **Dashboard mock-up:** shows how the proposed user experience works. Build it from HTML/CSS/SVG so labels and values stay legible and editable; do not ask an image model to render a fake dashboard with text.
- **Icon:** labels a small concept or control. An icon is not a replacement for a workflow illustration.

Do not use a generated image as the only explanation of a technical flow. Use a real diagram with arrows and labels for the flow, and use images as visual context where useful.

### Step 4 — Build, inspect, revise, export

Follow Sections 7–9. Do not export until all slide previews have been visually inspected.

---

## 3. Image Generation Rules — Action Scenes, Not Logos

This section is mandatory whenever generated images are appropriate or the user asks for images to represent slide content.

### 3.1 The key correction

**Do not pass the slide paragraph verbatim to an image generator and expect it to infer the right visual.** First convert the paragraph into a concrete visual scene. The image prompt must describe what the viewer should see happening.

A prompt such as “AICTE FDR Management Portal” or “secure financial document system” is too abstract and often produces a logo, emblem, app icon, or generic technology graphic. Instead describe a person, action, relevant object, environment, and composition.

### 3.2 Required prompt structure

For every generated visual, write a distinct prompt that identifies:

1. **Subject:** the person, team, object, or system being depicted.
2. **Action:** what is visibly happening at this exact moment.
3. **Topic-specific objects:** the actual documents, devices, equipment, locations, or data artifacts relevant to the problem statement.
4. **Environment:** a believable office, institution, control room, laboratory, field location, bank counter, hospital, factory, or other relevant setting.
5. **Visual movement:** a clear sense of action, interaction, transfer, comparison, hand-off, or progression.
6. **Composition:** camera angle, subject placement, foreground/background, and empty space required for slide text.
7. **Style:** a consistent visual language across the deck (for example, premium editorial realism, cinematic documentary photography, or polished 3D editorial illustration).
8. **Constraints:** no logos, no invented official seals, no legible fake text, no watermarks, and no decorative app-icon treatment.

The prompt should describe an **action-oriented still image**: the scene should feel active and in progress, even though the output is a static picture. Do not claim to generate animation or video when the output is a still image.

### 3.3 Mandatory negative direction

Unless the user explicitly asks for a logo or brand mark, include instructions equivalent to:

- Do not create a logo, emblem, badge, app icon, infographic symbol, or brand identity.
- Do not put the project name, organisation name, readable text, fake numbers, or random letterforms in the image.
- Do not create a flat icon on a plain background.
- Do not substitute generic glowing circuit boards, floating hexagons, robot heads, or random holograms for the actual task.
- Do not invent government seals, bank branding, official documents, signatures, or real institutional credentials.

### 3.4 Make the image explain the topic

Use the same topic nouns that appear in the problem model, but express them as visible objects and actions. For example:

| Abstract slide text | Better visual concept |
|---|---|
| Digital document submission | An institution administrator scanning or uploading a bank-issued document at a workstation. |
| Verification and scrutiny | An authorised officer comparing a submitted instrument with a separate reference record, with a discrepancy visibly highlighted on-screen. |
| Data moving between stakeholders | A realistic hand-off between an institution, a central office, and an authorised verification source; use arrows in the actual slide diagram for exact flow. |
| Deadline monitoring | A finance officer reviewing a wall display or workstation with a calendar timeline and an approaching-deadline indicator. |
| Renewal or replacement | An expiring document beside its replacement, with the officer updating the record. |
| Controlled approval | An authorised official reviewing a request and approval checklist; do not depict automatic release of funds. |

### 3.5 Visual continuity without repetition

- Establish one art direction for the whole deck: consistent lighting, colour temperature, contrast, realism level, and rendering style.
- Generate or select a different scene for each distinct process stage. Do not reuse the same person-at-laptop image on every slide.
- Vary scene type and camera composition: over-the-shoulder document review, close-up of an instrument, wide office scene, two-person review, workstation with timeline, or a controlled hand-off.
- Use people when the problem is performed by people. Show the actual work instead of turning every subject into a symbol.
- Do not put text-heavy images in small workflow cards. Keep generated images visually simple enough to read at presentation scale.
- Generate in the aspect ratio needed by the component. Leave a deliberate text-safe area when the image shares a panel with a heading or body copy.
- If several process stages must be compared, keep image framing and style consistent while varying the action and objects.

### 3.6 When not to generate an image

Do not generate a scene just to fill empty space. Use native diagrams for exact flows, architecture, state transitions, and role permissions. Use a real chart for metrics. Use official supplied assets for official logos. Use a simple icon for a small label. If image generation would make the slide less accurate or less readable, omit the image.

### 3.7 Image prompt review checklist

Before generating, verify that the prompt answers:
- Can a viewer identify the task without reading the slide title?
- Is there a person or object doing something specific?
- Does the scene belong to this problem statement rather than any generic IT presentation?
- Is it a scene rather than a logo or icon?
- Does the prompt avoid unsupported system integrations and fictional official branding?
- Is there space for slide text, and will the image crop work at the intended size?

---

## 4. Layout Archetype Library — Choose by Meaning

Use these as a flexible component library, not a mandatory slide sequence. Combine or adapt archetypes when the content requires it.

| Archetype | Best used for | Useful components |
|---|---|---|
| Hero scene + thesis | Introduce the problem domain and solution | Large action image, concise headline, one-line value proposition, metadata rail |
| Before / after transformation | Explain fragmented current practice versus proposed central process | Two contrasting zones, transformation arrow, outcome strip |
| Problem landscape | Show several distinct causes or risks | Risk map, annotated scene, severity hierarchy, cause-and-effect chain |
| Horizontal process flow | Explain a short linear workflow | Numbered stages, directional arrows, stage labels, selective scene images |
| Swimlane workflow | Show hand-offs between roles | Role lanes, actions, system events, human decision gates, outputs |
| Lifecycle loop | Show recurring or long-running entities | Circular or elliptical stages, renewal/review loop, terminal states |
| Decision tree | Explain verification, exception handling, or approval logic | Decision diamonds, yes/no branches, review queues, escalation paths |
| Layered architecture | Explain application, services, data, integrations, and security | Architecture bands, connectors, trust boundaries, optional integrations |
| Data lineage / movement | Show how information moves and changes | Source nodes, validated records, stores, event stream, destination views |
| Dashboard + detail view | Show what a user or administrator can monitor | Built dashboard mock-up, status summary, timeline, filtered record detail |
| Timeline / milestone view | Explain deadlines, deployment, or recurring actions | Timeline, milestones, alerts, owner and action labels |
| Stakeholder ecosystem | Explain value and responsibility across groups | Stakeholder map, input/output relationships, responsibility labels |
| Comparison matrix | Compare baseline and proposed capabilities | Concise rows, evidence indicators, limitations column |
| Evidence / test matrix | Demonstrate prototype readiness | Test scenarios, expected result, observed status, evidence reference |
| Roadmap | Explain phased implementation | Milestone path, dependencies, decision gates, deliverables |
| KPI / impact framework | Explain how success will be measured | Metric name, definition, baseline, target if supplied, measurement source |

### Composition diversity rules

- Avoid using the same layout archetype on two consecutive slides unless the user explicitly requests a repeated pattern.
- Avoid using more than one dense card-grid slide in a six-slide deck unless the content genuinely demands it.
- Do not make every workflow stage a separate rounded card. Use rails, lanes, diagrams, numbered sequences, timelines, or grouped phases where clearer.
- Avoid repeating the same image placement (e.g. always image-right/text-left) across every slide.
- Change the visual rhythm between slides: full-width scene, split panel, diagram-led slide, dashboard-led slide, comparison, and evidence-led slide.
- Use whitespace deliberately. Do not fill every empty area with decorative chips, badges, icons, or ribbons.

---

## 5. Content and Slide Narrative

### 5.1 Default six-slide SIH narrative

Use this as a narrative guide, not a fixed layout template. The order may change when the problem statement demands it.

1. **Context and proposition:** What problem domain is being addressed, who needs the solution, and what is being proposed?
2. **Problem and current-state gap:** Where does the current process break down, and what are the consequences?
3. **Proposed workflow:** How does the solution work from initiation through review, decision, and outcome?
4. **Technical design and governance:** How is the solution structured, secured, integrated, and controlled?
5. **User experience, feasibility, and impact:** What will users see, what can the prototype demonstrate, and how will value be measured?
6. **Validation, implementation, and evidence:** What scenarios have been tested, what remains dependent on external systems, and what is the delivery path?

Do not force references, a QR code, or a benchmark chart into a slide if those elements do not exist or are not useful. Include citations and demo links when provided and verified. Preserve any mandatory SIH submission fields or official template elements supplied by the user.

### 5.2 Slide writing standards

- One central message per slide.
- Prefer meaningful labels and concise explanations over paragraphs.
- Use specific nouns and verbs from the problem statement.
- Show the system state before and after an important action.
- Explicitly identify human decision gates and system automation boundaries.
- Do not use vague phrases such as “AI-powered”, “seamless”, “next-generation”, “fully automated”, or “real-time integration” unless the implementation and evidence support them.
- Use “proposed”, “prototype”, “illustrative”, “conditional”, or “subject to authorisation” where appropriate.
- Explain acronyms at first use when the audience may not know them.

---

## 6. Problem-Specific Design Map — AICTE Security Deposit / FDR Management

When the problem statement concerns the AICTE Security Deposit / Fixed Deposit Receipt (FDR) Management Portal described by the user, use the following content model and visual direction. This is a starting point for a tailored deck, not a new fixed template.

### 6.1 System narrative

The proposed portal centralises institution-wise and instrument-wise security-deposit/FDR records; supports document submission and scrutiny; distinguishes institution-submitted information from details independently confirmed through an authorised bank or financial source; monitors validity, maturity, renewal, and replacement deadlines; manages release/refund requests through prescribed conditions and competent-authority approval; and provides role-controlled dashboards, alerts, document history, and audit trails.

### 6.2 Actors and entities

**Actors:**
- Institution administrator / authorised institutional submitter.
- AICTE Regulation Bureau official / scrutiny officer.
- Competent authority responsible for an approval or release decision.
- Bank or financial verification source, only where a legitimate and authorised verification mechanism is available.
- Portal administrator / security administrator.

**Core entities:**
- Institution record.
- Security deposit / FDR instrument record.
- Submitted FDR document and supporting documents.
- Verification result and discrepancy observation.
- Validity and maturity dates.
- Renewal or replacement instrument.
- Release / discharge / refund request.
- Review, approval, rejection, and audit events.
- Alert, reminder, escalation, and status history.

### 6.3 Suggested slide composition map

Use the existing approved theme, but choose components and layouts that fit this lifecycle.

| Slide | Main message | Recommended composition | Visual treatment |
|---|---|---|---|
| 1 — Solution proposition | A single secure workspace can make the FDR lifecycle visible and traceable. | Hero scene + strong thesis + compact scope/metadata rail. | Generate an action scene of an authorised finance/regulatory officer reviewing a fixed-deposit document at a workstation, with a subtle digital record context. Do not generate an AICTE or bank logo. |
| 2 — Current-state problem | Fragmented records make status, missing documents, deadlines, and follow-up difficult to track. | Before/after transformation or problem landscape; avoid a generic row of three problem cards. | Show scattered paper folders, spreadsheets, email printouts, and a calendar on one side transitioning into a structured central record view on the other. Use actual slide shapes/arrows for the transition. |
| 3 — Instrument lifecycle | Every FDR moves through submission, scrutiny, verification, monitoring, renewal/replacement, and possible release. | Swimlane + lifecycle sequence. Use lanes for Institution, Portal/System, AICTE Official, and Authorised Verification Source (conditional). | Use a precise native diagram for all arrows and hand-offs. Add only two or three action scenes where they improve comprehension: submission, scrutiny, and renewal/release. |
| 4 — Architecture and trust | Financial records require controlled access, secure storage, auditability, and carefully bounded integrations. | Layered architecture with trust boundaries and a governance rail. | Diagram Institution Portal → Application/API → Workflow & Notification Services → Encrypted Document/Record Store → Official Dashboard. Add RBAC, audit log, encryption, and backup controls. Render any bank verification connector as optional/conditional, not as a guaranteed live integration. |
| 5 — Monitoring experience | Officials need a consolidated view of instrument status and upcoming actions. | Dashboard + record detail + maturity timeline. | Build a legible HTML/CSS dashboard mock-up showing active, expiring, matured, renewed, released, and pending states. Use clearly labelled synthetic records if populated with sample values. Add one alert-to-renewal timeline. Do not generate the dashboard as a raster image. |
| 6 — Validation and measurable value | The prototype should prove lifecycle handling, controls, and visibility through concrete scenarios. | Test matrix + KPI measurement framework + phased integration/rollout strip. | Show scenarios: new FDR submission, missing document, discrepancy flagged, approaching maturity reminder, renewal/replacement, and authorised release processing. Define measures such as record completeness, verification turnaround, reminder lead time, overdue-case visibility, and manual follow-up effort. Do not fabricate results or percentages. |

### 6.4 Exact workflow logic to preserve

Use this workflow as the basis for the slide diagram. Do not compress it into vague “upload → AI verification → approval” boxes.

1. **Institution submits:** an authorised institution user submits the instrument details and FDR/supporting documents.
2. **Portal records:** the system creates an institution-wise and instrument-wise record, records submission metadata, and stores documents securely.
3. **Initial completeness checks:** the portal checks required fields and document presence. Incomplete submissions are returned or flagged for correction according to the configured workflow.
4. **Official scrutiny:** an authorised official reviews the submitted details and supporting documents, records observations, and flags discrepancies requiring further scrutiny.
5. **Independent verification (conditional):** where a legitimate bank-issued verification mechanism exists and is formally authorised, the portal may obtain or record an independent verification result. Clearly distinguish this from institution-submitted data. If no mechanism exists, show manual/official verification status rather than pretending an API exists.
6. **Active monitoring:** the system tracks validity and maturity dates and configured renewal/replacement timelines.
7. **Reminder and escalation:** reminders are sent to the relevant institution and/or officials ahead of deadlines; overdue and unresolved items appear in follow-up queues.
8. **Renewal/replacement:** the institution submits a new or replacement instrument; officials scrutinise it; the record history preserves the previous instrument and the new status.
9. **Release/refund request:** the institution submits a request where applicable; officials review prescribed conditions and documents; the competent authority makes the decision.
10. **Controlled closure:** only after the required authorised decision is recorded does the portal update the administrative status to released/discharged/refunded, as applicable. The portal is a tracking and workflow system; do not imply that it itself transfers money.

### 6.5 Security and compliance depiction

Show security controls as concrete layers and permissions, not as decorative shield icons alone:
- Role-based access control for institutions, scrutiny officials, competent authorities, and administrators.
- Encryption for data in transit and at rest, if included in the proposed design.
- Controlled document access and secure storage.
- Append-only or tamper-evident audit history where technically implemented; otherwise label it as a proposed audit control.
- Logged submissions, views where appropriate, edits, verification observations, approvals, and status transitions.
- Configurable retention, backup, and recovery policies where they are part of the proposal.
- Least-privilege permissions and separation of scrutiny from final authorisation where applicable.

Do not claim regulatory compliance certification, bank-grade security, legally binding verification, or a formal AICTE/bank integration unless it is verified and supplied by the user.

### 6.6 FDR-specific visual prompt examples

Use these as prompt patterns. Adapt the framing and art direction to the deck rather than repeating one image six times.

**Hero — officer reviewing an instrument**
> Premium editorial realism, wide 16:9 composition. In a professional regulatory finance office, an authorised Indian administrative officer carefully reviews a physical fixed-deposit receipt and supporting paperwork beside a desktop monitor showing a clean, abstract digital records interface. The officer is actively comparing the document with the record, focused expression, natural office lighting, subtle navy and warm-neutral palette, realistic paper and desk details, cinematic but credible documentary photography. Place the person and document toward the right half, leave uncluttered negative space on the left for slide title. No readable text, no logos, no government seals, no bank branding, no watermarks, no app icon, no floating hologram.

**Submission — institution uploads the FDR**
> Over-the-shoulder editorial scene inside an institution's administration office. An authorised staff member scans a fixed-deposit receipt and supporting papers, then uploads the document using a desktop workstation. The physical instrument is clearly the focus, with the monitor showing only an abstract upload progress panel without readable words. Active hand movement, realistic office environment, crisp document detail, consistent premium editorial visual style, horizontal crop. No logos, no official seals, no legible text, no watermarks, no logo or icon composition.

**Scrutiny — compare and flag a discrepancy**
> Close, cinematic documentary view of a regulatory scrutiny officer comparing two separate financial record sources on a desk: a submitted fixed-deposit receipt and an electronic reference record on a monitor. The officer is actively checking a date and amount, with a subtle amber highlight on one inconsistent field on the screen but no readable text. The scene should communicate careful human review and discrepancy detection, not automatic AI approval. Realistic office lighting, professional and restrained visual tone, landscape composition. No institution or bank logo, no official seal, no fake text, no watermarks, no app icon.

**Maturity monitoring — approaching deadline**
> A finance officer at a workstation reviewing a clear calendar-style maturity timeline beside a secured financial document folder. One upcoming date is visually emphasised with a restrained amber alert indicator, while other dates remain neutral. The person is actively checking the schedule and preparing a follow-up action. Premium editorial realism, believable office setting, navy and warm-neutral palette, dynamic over-the-shoulder camera angle, horizontal image with space for a slide caption. No readable dates or text, no logos, no random holograms, no watermarks.

**Renewal — old and replacement instrument**
> A realistic close-up of an authorised office employee placing a newly issued fixed-deposit document beside the earlier instrument while updating the corresponding record on a workstation. Both documents are clearly distinct, and the person's hands and focused work communicate replacement and continuity of record history. Professional financial-administration setting, soft directional light, subtle navy accents, premium editorial photography, horizontal composition. No legible text, no bank branding, no signatures, no official seals, no logos, no watermarks.

**Release request — controlled authorisation**
> A competent administrative authority and a scrutiny officer reviewing a security-deposit release request together at a professional office desk. They are examining supporting documents and a checklist before a decision; the scene communicates review, responsibility, and controlled authorisation rather than automatic payment. Natural gestures, realistic paper files and workstation, restrained institutional atmosphere, premium editorial photography, horizontal crop. No fake government seal, no bank branding, no readable text, no money transfer imagery, no logos, no watermarks.

---

## 7. Technical Architecture & Implementation Rules

### 7.1 Slide structure

Every slide must use the established `<SlideShell>` or the equivalent existing wrapper. Maintain the approved theme tokens and shared primitives. Components should be created for the slide's actual content—not forced into a pre-existing card template.

Keep content modular:
- Shared: `SlideShell`, typography, colour tokens, spacing, buttons/labels, footer, base surfaces.
- Domain-specific: workflow stages, role lanes, lifecycle nodes, trust boundaries, charts, dashboards, test matrices, and scene panels.
- Avoid adding one-off CSS hacks when a reusable semantic component can be created.

### 7.2 Canvas and height budget

- Canvas: **1920 × 1080 px**, aspect ratio **16:9**.
- Preserve the existing header and footer dimensions if the project already has a working SIH shell.
- Use the available vertical space deliberately. The previous 920 px content-height guideline is a useful ceiling, but verify the actual shell dimensions rather than blindly hardcoding it.
- No page scrolling, clipped cards, cut-off headings, overlapping labels, or content hidden below the footer.
- Keep adequate margins and consistent alignment across slides.

### 7.3 Typography

If the existing approved SIH design uses Times New Roman, retain it:

```css
font-family: 'Times New Roman', Times, 'Nimbus Roman No9 L', Georgia, serif;
```

Do not force a new typeface onto an established deck. Preserve the project's title/body hierarchy, line-height, and readable minimum sizes. Use left alignment for compact card labels and bullet lists. Use justified alignment only for genuinely wide narrative paragraphs where it remains legible; do not justify narrow columns.

### 7.4 Workflow diagrams

A correct workflow diagram must include:
- Directional connectors with unambiguous arrowheads.
- Clear start and end states.
- Named actors or swimlanes where ownership changes.
- Explicit decision nodes for verification, rejection, exception, or approval.
- Status labels that distinguish submitted, under review, verified, discrepant, renewed, released, and pending states where applicable.
- Conditional integrations shown with dashed or otherwise differentiated connectors and a clear “where authorised/available” label.
- Enough spacing that connectors do not cross labels or imply false relationships.

Never use decorative arrows that do not represent a real data or process transition. Do not put every step inside an identical card if a continuous process rail or swimlane is clearer.

### 7.5 Charts, metrics, and tables

- Use real values supplied by the user or clearly labelled synthetic sample values.
- Do not create arbitrary percentages to make charts look impressive.
- When outcome data is unavailable, create a **measurement framework**: metric, definition, baseline method, target (only if supplied), and data source.
- Keep tables concise and readable at 1920 × 1080. Do not shrink text to fit excessive content; simplify the table instead.

---

## 8. Existing React & PPTX Workflow

Retain the current project architecture and commands unless the repository contains a newer working pipeline. Inspect the repository before changing paths or scripts.

### Quick-start commands

```bash
# Start local development server
npm run dev

# Build and validate the React bundle
npm run build

# Capture high-resolution slide previews
node .agents/skills/presentation-builder/scripts/capture_slides.js

# Compile the captured slides into PowerPoint
node .agents/skills/presentation-builder/scripts/generate_pptx.js
```

If the scripts live elsewhere, use the real paths found in the repository rather than assuming the paths above.

### Export pipeline

- `capture_slides.js` should capture each slide at the full 1920 × 1080 canvas size.
- `generate_pptx.js` should place the slide images into a 16:9 widescreen PowerPoint deck (10 × 5.625 inches unless the existing pipeline specifies otherwise).
- Preserve the project's established output locations. Do not claim that a file was copied to Desktop or Downloads unless the script actually confirms it.
- Confirm that the final PPTX opens and contains all expected slides.

### Editable source

Keep React source, CSS, diagrams, and data definitions clean and maintainable. The exported PPTX may use full-slide images if that is the established pipeline, but the source presentation must remain easy to update and regenerate.

---

## 9. Visual Quality Assurance — Inspect Every Slide

Do not rely only on a successful React build. Open and inspect every captured slide image at presentation size.

### Layout and design
- [ ] 16:9 canvas is correct on every slide.
- [ ] Existing approved theme, type system, footer, and shell are preserved.
- [ ] At least four composition families are used in a six-slide deck.
- [ ] Consecutive slides do not repeat the same high-level layout.
- [ ] The deck does not default to card grids for every section.
- [ ] The composition has visual rhythm and intentional whitespace.
- [ ] Every slide communicates one clear takeaway.

### Images
- [ ] Images show topic-specific people, tasks, documents, or environments—not generic logos or app icons.
- [ ] Each image has a specific action and a clear relationship to its slide.
- [ ] No image is stretched, squashed, pixelated, or awkwardly cropped.
- [ ] People, documents, and objects are not obscured by text overlays.
- [ ] No generated image contains fake logos, seals, watermarks, or distracting pseudo-text.
- [ ] Images are used only where they add explanatory value.

### Workflows and architecture
- [ ] Every arrow represents a real hand-off or data movement.
- [ ] Actors, decision points, outcomes, and exceptions are clear.
- [ ] Human review and competent-authority approvals are not misrepresented as automatic actions.
- [ ] Optional or unauthorised integrations are visibly marked as conditional.
- [ ] The diagram is readable without verbal explanation.

### Content accuracy
- [ ] No unsupported performance figures or fabricated outcomes.
- [ ] Proposed, implemented, tested, and externally dependent capabilities are distinguished.
- [ ] Synthetic records and mock screens are labelled where appropriate.
- [ ] No unverified partnership, bank integration, official approval, or certification is implied.
- [ ] All references and QR destinations are verified.

### Final export
- [ ] `npm run build` completes successfully.
- [ ] All slide screenshots are captured and inspected.
- [ ] No text, chart, image, or footer is clipped.
- [ ] PPTX generation completes successfully.
- [ ] The final `.pptx` exists at the actual output path and contains all slides.

---

## 10. Final Operating Instruction

For every new deck, follow this sequence:

1. Read the problem statement and extract its actors, entities, lifecycle, decisions, constraints, and evidence.
2. Write the system narrative and slide composition map before coding.
3. Select a different layout archetype for each slide based on the information being explained.
4. Decide which content needs a native diagram, which needs a dashboard/chart/table, and which benefits from a generated action scene.
5. For every generated image, create a scene-specific prompt using Section 3. Never feed a slide paragraph directly into image generation as the sole prompt.
6. Build the slides while preserving the existing approved theme and shell.
7. Inspect every slide image, correct repetition and visual inaccuracies, then export and verify the PPTX.

**Final quality test:** If the project name and slide text were removed, would the imagery and composition still make it reasonably clear what real-world process this deck is about? If not, the visuals are too generic. Redesign them around the actual people, documents, decisions, environments, and data flow of the problem statement.
