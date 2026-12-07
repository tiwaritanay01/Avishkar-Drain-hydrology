from pptx import Presentation

prs = Presentation(r"C:\Users\tiwar\Downloads\aavishkar_2026_deck.pptx")
print("Width (in):", prs.slide_width.inches, "Height (in):", prs.slide_height.inches)
colors = set()
for i, s in enumerate(prs.slides, 1):
    print(f"\n=== SLIDE {i} ===")
    if s.background.fill.type is not None:
        try:
            print("  BG:", str(s.background.fill.fore_color.rgb))
        except Exception:
            pass
    for sh in s.shapes:
        if hasattr(sh, "fill") and sh.fill.type is not None:
            try:
                colors.add(("fill", str(sh.fill.fore_color.rgb)))
            except Exception:
                pass
        if sh.has_text_frame:
            sizes = set()
            fonts = set()
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if r.font.size:
                        sizes.add(round(r.font.size.pt, 1))
                    if r.font.name:
                        fonts.add(r.font.name)
                    try:
                        colors.add(("text", str(r.font.color.rgb)))
                    except Exception:
                        pass
            txt = sh.text_frame.text.replace("\n", " // ")
            print(f"  BOX ({sh.left.inches:.2f},{sh.top.inches:.2f},{sh.width.inches:.2f}x{sh.height.inches:.2f}) pts={sorted(sizes)} fonts={sorted(fonts)}: {txt}")
        if sh.has_table:
            for r in sh.table.rows:
                print("    ROW:", [c.text.replace("\n", " ") for c in r.cells])
        if sh.has_chart:
            c = sh.chart
            print("    CHART:", c.chart_type, c.chart_title.text_frame.text if c.has_title else "")
            for ser in c.series:
                print("      SER:", ser.name, list(ser.values))
print("\nCOLORS:", sorted(colors))
