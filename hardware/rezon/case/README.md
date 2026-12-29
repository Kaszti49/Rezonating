# Rezon case, revision A

Machined case for the Rezon board revision B: aluminium base, POM top, three hidden screws from below, geophone clamped
in the base, three steel feet. Ø56 × 64 mm, about 310 g with the geophone. **Nothing has been made or tested yet.**

## What to send to the machinist

`out/rezon-burkolat-RZ-C-revA.zip`: the drawing set (`rezon-burkolat-gyartasi-rajz-hu.pdf`, 11 A3 sheets, Hungarian) and
the STEP file of every part plus the assembly.

## Settle before anything is machined

1. **Confirm the SM-24's height.** The Ø25.5 bore is final (checked by Kaszti, 2026-12-16). Depth = measured height + 0.5;
   the drawn 32.5 assumes the nominal 32 mm.
2. **Pick the M3 insert** and take its hole size from its datasheet (drawn: Ø4).
3. **One sample set first**, test-assembled with the real board.
4. **Wi-Fi range** in the closed case. The aluminium is 15.6 mm from the antenna (Espressif asks for 15), but two M2.5
   screws are at 14.4 mm and two brass inserts at 14.6 mm.

## Change a size

All sizes are in class `P` of `rezon_case.py`. Change one, then from the repo root:

```bash
uv run --no-project --python 3.12 --with build123d==0.14.0 python hardware/rezon/case/rezon_case.py
uv run --no-project --python 3.12 --with build123d==0.14.0 --with reportlab --with shapely python hardware/rezon/case/rezon_case_drawings.py
```

The first writes the STEP files and `out/fit_report.txt`, and must end with `RESULT: OK`. The second writes the PDF and
fails if a written dimension differs from the distance it spans. Leader texts (radii, threads, hole sizes) and notes are
not checked that way: read them. Then make the ZIP again.

`fonts/osifont-lgpl3fe.ttf` is osifont (LGPL 3 with font exception), an ISO 3098 style drawing font.
