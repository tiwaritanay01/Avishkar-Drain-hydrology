# Aavishkar 2026 Presentation Polish & QA Report

**Deliverables:**
- **Polished PPTX:** `outputs/aavishkar_2026_deck_polished.pptx` (copied to `C:\Users\tiwar\Downloads\aavishkar_2026_deck_polished.pptx`)
- **Editable Source Script:** `scripts/build_aavishkar_deck.py`
- **Generated Action-Scene Assets:**
  - `outputs/deck_assets/s02_control_room_engineer.jpg` (Slide 2)
  - `outputs/deck_assets/s05_monsoon_flooded_road.jpg` (Slide 5)
  - `outputs/deck_assets/s06_workers_desilting_basin.jpg` (Slide 6)
- **Independent Viewer Renders (Microsoft PowerPoint COM → PDF → `pdftoppm` 150 DPI PNG):** `outputs/deck_preview_polished/slide-1.png` .. `slide-6.png`

---

## 1. Summary of Design & Layout Changes
1. **Visual Identity & Blind-Judging Preserved:** `16:9` widescreen (`13.333 × 7.5 in`), Times New Roman throughout, blue-green pastel palette (`#1F4350`, `#2F5566`, `#3F7F9E`, `#3F8173`, `#A8D8C8`, `#D7ECE3`, `#E2F0EF`, `#F4FAF9`), zero neon colors, and no names, institution names, or logos. Added a thin 6-step section progress bar across Slides 2–6.
2. **Slide 1 (Title):** Asymmetric dual-rail cover preserving title, subtitle, category (`Engineering and Technology`), level (`UG`), blank `Slot No.` and `Team / Project Code` lines, and blind-judging notice (no technical content).
3. **Slide 2 (Problem, Solution & USP):** Shortened all 6 problem/solution bullets to `8–10` words each (`<= 12 words`, `16.5 pt`), added editorial action scene (`s02_control_room_engineer.jpg`) beside a native `Full drain → Gate → Spare room` schematic, and highlighted the capacity-aware diversion USP banner across the bottom.
4. **Slide 3 (Technical Approach):** Rebuilt as a clear dual-branch architecture: solid closed-loop `CONTROL BRANCH` (`Inputs → SWMM Network → Controller → Gates & Basin → Outputs` plus 60 s feedback arrow, `BUILT` / `TESTED` badges) separated from the dashed offline `FORECAST BRANCH` (`100 Storms → GCN + GRU → 15-Min Forecast → PROPOSED: Surrogate-driven control`, `TESTED` / `PROPOSED` badges). All body text `>= 16 pt`.
5. **Slide 4 (Feasibility & Viability):** Replaced the single log-scale chart with two linear-scale native PowerPoint `COLUMN_CLUSTERED` charts:
   - Chart A: Moderate storms (`Design (grav)`, `Design (pump)`, `July 2024 (grav)`, `July 2024 (pump)`), linear `m³` (`No control`, `Rule-based`, `MPC`).
   - Chart B: `198 mm` cloudburst (gravity) `%` flood change vs `No control` (`Rule-based: +1.7%, +1.1%, +0.7%, +1.1%`; `MPC: −2.6%, −2.5%, −2.5%, −2.5%`).
   - Kept the 5-row Built/Tested/Proposed table (`16 pt`) and added the explicit callout: *"MPC is not best everywhere: rules beat MPC on the pumped July 2024 replay (196 vs 303 m³)."*
6. **Slide 5 (Impacts & Benefits):** Replaced the 3-card grid with a left-hand documentary monsoon street scene (`s05_monsoon_flooded_road.jpg`), 3 stacked horizontal stakeholder strips (`Drain operators`, `Planners`, `Residents (potential)`), and 4 bottom simulation-labelled KPI cards (`−40 to −44%`, `−80 to −89%`, `−2 to −4%`, `0.00 m³`).
7. **Slide 6 (Research & References):** Top-left 5-row comparison table (`16 pt`), top-right catch-basin desilting scene (`s06_workers_desilting_basin.jpg`), and bottom two-column list of all 10 references at `12 pt`.
8. **Speaker Notes:** Added plain-language ~30-second spoken scripts (`65–105` words) to every slide (`1–6`).

---

## 2. QA Verification Results
- **Independent Viewer Render Inspection:** All 6 slides rendered via Microsoft PowerPoint COM → PDF → PNG (`150 DPI`) and visually inspected. Two layout issues caught on Pass 1 (table row wrap overlap on Slides 4 and 6, and negative-bar fill/tick placement on Slide 4 Chart B) were fixed and re-verified clean on Pass 2.
- **Number Cross-Check (`outputs/mpc_final_comparison.csv` & poster v7):**
  - Moderate storms: `3,126 / 1,890 / 1,810 m³` (Design gravity), `3,127 / 1,814 / 1,756 m³` (Design pumped), `1,765 / 354 / 276 m³` (July 2024 gravity), `1,765 / 196 / 303 m³` (July 2024 pumped) — all match rounded `outputs/mpc_final_comparison.csv` values.
  - 198 mm cloudburst `%` changes vs passive: Rule-Based `+1.7%, +1.1%, +0.7%, +1.1%`; MPC `−2.6%, −2.5%, −2.5%, −2.5%` — exact match to `outputs/mpc_final_comparison.csv`.
- **Forbidden Terminology Scan (all 6 slides + speaker notes):** `0` hits for `first of its kind`, `novel`, `real-time`, `digital twin`, `deployed`, `validated`, `solves flooding`, or `AI controls the gates`.
- **Typography Check:** Minimum body/table font size across Slides 2–6 = `16.0 pt` (excluding `12 pt` references on Slide 6, `10.5 pt` progress strip/footer, and native chart axis/value labels).
- **What Could Not Be Verified / Limitations:** Visual aesthetics and speaking timing are verified via rendered PNG inspection and word count (`65–105` words/slide), not live venue projector playback.
