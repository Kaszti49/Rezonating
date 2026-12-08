# Stacker v2: BOM research

Date: 2026-12-08. Input: BRIEF.md (same folder). Status: research draft. Nothing here is ordered.

**How to read the labels**
- **[C] checked**: I saw the value on the product page, in the datasheet or in a seller listing. The source is named.
- **[E] estimated**: my own calculation or judgement, or a typical value.
- **[?] not confirmed**: the part number or value still needs checking before anyone orders.

Prices are given as found, in the currency the page used, on 2026-12-08 unless another date is stated.

**Where things come from**
- Asian makers and sellers are the default.
- A European brand appears only where I found no good Asian option, and it is marked **EU fallback**.
- A few prices come from EU or US retailers. They are marked **ref price** and are there only to show the price level.

---

## 0. Geometry budget (the bin decides everything)

Formulas from BRIEF.md:
- Aisle = 900 − 2×40 (frame) − 2×(D + 20 shelf back) = **780 − 2D**.
- The head turning with a bin sweeps a circle of diameter ≈ diagonal(bin or head plate) + 40.
- That circle must clear both bin fronts by at least 20 mm on each side.

| Candidate bin (outer D × W × H) | Aisle | Sweep Ø (bin diagonal + 40) | Clearance per side | Result |
| --- | --- | --- | --- | --- |
| **F3 drawer, 205 × 135 × 78** | **370** | 245.5 + 40 = **285.5** | **42** | **pass** |
| F3 drawer, with a head plate of about 215 × 145 | 370 | 259.3 + 40 = 299.3 | 35 | pass |
| Sakae Z-1NTM, 200 × 126 × 90 | 380 | 236.4 + 40 = 276.4 | 52 | pass |
| Tanko TKI-1-2, 240 × 120 × 70 | 300 | 268.3 + 40 = 308.3 | −4 | fail |
| Shuter ST2, 235 × 120 × 56 | 310 | 263.9 + 40 = 303.9 | 3 | fail |
| Shuter A6V, 248 × 150 × 83 | 284 | 289.8 + 40 = 329.8 | −23 | fail |
| Trusco Van Rack drawer, about 302 deep | 176 | > 340 | negative | fail |

**Rule of thumb:** with this 900 mm box, a bin deeper than about 215 mm fails the 20 mm sweep clearance. If the box ever grows wider, the deeper Taiwanese drawers (Tanko, Shuter) come back into play.

**Bin count, rough [E]:**
- **Rows per wall:** about 17. The row pitch is about 95 mm (78 bin + 2 shelf + 15 gap) over about 1650 mm of usable height.
- **Columns per wall:** about 13. The column pitch is about 140 mm (135 bin + 5 gap) over about 1800 mm.
- **Total:** about 17 × 13 × 2 ≈ **440 bins**, minus the hatch zone and minus the end bays the head cannot reach.
- layout.py must compute the real number.

**Head offset (open issue, layout.py):**
- The head turns beside the column, not on it.
- The column is a 40 × 160 profile with its 160 side along X.
- So the theta axis must sit about 80 + 150 + 15 ≈ **245 mm** from the column centre along X [E].
- That costs X reach at one end of each wall.

---

## 1. Bins (most important)

### Recommended: F3 drawer-type parts box ("抽屉式零件盒 F3"), clear drawer

This is a generic Chinese pattern. Several brands sell the same mould: Haisdike (海斯迪克), Lijiahe (LJH), and others.

| Field | Value |
| --- | --- |
| Outer dimensions | 205 D × 135 W × 78 H mm [C]. Same value on the JD listing (F3 蓝透 205\*135\*78), the Haisdike listing and haori.tw LJH-F3 |
| Inner (drawer) dimensions | 175 × 122 × 68 mm [C]. Single source (haori.tw) |
| Parts | Coloured shell plus clear (透明) drawer. Shell blue, grey or yellow [C] |
| Material | Shell PP, drawer PS or PP [E]. Not stated on the pages I could read |
| Front | Moulded handle lip with a label slot or label window on the drawer front [E, inferred from photos and the product type]. **Confirm on a sample** |
| Bottom | Flat [E] |
| Price | NT$107 each (originally NT$118) on haori.tw [C, date not shown]. Haisdike gnjz-73 / KC65-4 F3 at ¥38 CNY on Suning [C, listing now off-shelf; pack size unclear]. Bulk price on 1688 is likely ¥10–20 each [E] |
| Links | https://haori.tw/product/296-%E6%8A%BD%E5%B1%9C%E6%94%B6%E7%B4%8D%E7%9B%92F3 · https://product.suning.com/0000000000/12112509458.html · JD overview: https://www.jd.com/chanpin/1446468.html |
| CAD | None from any maker. Model it from the measurements of two bought samples |

Why this one:
- It is the only uniform, rigid, clear-front, labelled bin I found that fits the 215 mm sweep limit.
- It is very cheap, so 400+ pieces are affordable.
- It looks clean and is not a louvre hang bin.

The other F sizes give room to change later (outer D × W × H, mm) [C]:
- F0 140 × 90 × 40
- F1 180 × 95 × 50
- F2 185 × 110 × 60
- F4 290 × 180 × 110
- F5 220 × 108 × 55
- F6 240 × 130 × 73/78
- F7 320 × 160 × 85

**Robot interface [E]:**
- The Y hook drops behind the drawer's front handle lip, pulls the drawer onto the head plate and pushes it back.
- The drawer slides on its flat bottom.
- No change to the bin is needed if the lip is at least 3 mm deep. **Check on the sample.**

### Alternative: Sakae (サカエ, Japan) Z-1NTM parts box, clear

| Field | Value |
| --- | --- |
| Outer dimensions | W126 × D200 × H90 mm [C]. Some listings give H92 |
| Inner dimensions | W98 × D181 × H85 mm [C] |
| Volume and load | 1.4 L, max 4 kg [C] |
| Material | PP, clear [C] |
| JAN | 4549347451688 [C] |
| Price | ¥880 incl. tax (¥800 excl.) on ASKUL [C]. About 8× the F3 price per bin |
| Product link | https://www.askul.co.jp/p/E651087/ |
| Catalogue | https://www.sts-sakae.co.jp/p_webcatalog/pageview_2015/pdf/0756.pdf (pages 0754–0759 cover the range) |
| Downsides | No label holder confirmed. The lidded Z-1NFTM has a name tag (https://store.shopping.yahoo.co.jp/tatsumax/sakae-z1nftm.html). The box is designed for louvre hooks, so the robot would need a printed hook adapter |

**Rejected bins (all fail the sweep check):**
- Tanko TKI-1-2: https://www.tanko.com.tw/products-detail/tki-1/
- Shuter ST2: https://www.shuter.com.tw/tw/product/st/st2drawer
- Shuter A6V: https://www.shuter.com.tw/tw/product/st/a6vdrawer
- Trusco Van Rack drawers

Turned sideways, these drawers would make the walls even shallower, but then the label sits on the long side. That is not worth it.

### How the bins sit in the walls

**Recommended: custom bent sheet-metal shelf strips [E].**
- Material: 1.5 mm aluminium (5052), laser-cut and bent into an L or a shallow U, 205 mm deep.
- Each strip spans 2–3 bin columns between the 4040 posts and is screwed to them with M6 T-nuts.
- Printed rear stops (PETG) and a 2 mm locating bump per bin slot give every bin a repeatable position.
- Shelf back is 20 mm, as in the budget.
- Source: a sheet-metal service such as JLCCNC or a 1688 shop.
- Price: about US$400–600 for about 70 strips [E].
- CAD: your own.

**Alternative: the F3 shells themselves, interlocked into a wall.**
- The robot pulls only the drawers.
- This is cheaper and looks factory-made.
- Risks:
  - Tolerances stack up over 17 shells, so every row needs its own calibrated Z.
  - The drawer stop tab may block a full pull-out.
  - The shells carry the load and need a backing panel.
- Choose this only if a sample shows the drawer comes out freely.

---

## 2. Aluminium extrusion (40 series, slot 8)

**Slot geometry**

Misumi Japan's HFS8 "8 series" has a **10 mm** slot, so it is **not** slot 8 and should not be used. The European-standard 40 slot-8 profile has these dimensions:

| Dimension | Value | Source |
| --- | --- | --- |
| Slot opening | 8.0 mm [C] | Motedis 40×40L I-type: https://www.motedis.com/en/Profile-40x40L-I-Type-slot-8 (European reference) |
| Slot opening | 8.2 mm [C] | Nanjing Hengfeng HF-8-4040B |
| Groove depth | 12 mm [C] | Motedis |
| Core hole | Ø6.8 mm, tap M8 [C] | Hengfeng; Motedis says the core takes M8 |
| Wall / lip thickness | 2.5 mm [C] | Hengfeng |
| Undercut width | about 14–16 mm [E] | Measure it, or take it from the maker's DWG, before modelling the T-nuts |

### Recommended: Misumi China economy European-standard slot 8 (经济型 欧标40型材 槽宽8mm)

| Use | Profile | Part number | Qty [E] | Price |
| --- | --- | --- | --- | --- |
| Posts, frame, shelf posts | 4040 | LCF8-4040-L (standard) or LCFL8-4040-L (light) [C, family]. Cut-length suffix in mm | about 40 m | Not read [?]. About ¥30/m [E] |
| Top and bottom X rails (carry HGR15) | 4080 | LCF8-4080-L [C] | about 4 m | ¥54.04/m discounted [C] |
| Top and bottom X rails, light version | 4080 | LCFL8-4080-L [C] | — | ¥47.81/m [C] (another page shows ¥64/m) |
| Column (Z rails on it) | 40160 | LCF8-40160-L [C, size exists in the family] | about 2 m | Not found [?]. About ¥110/m [E] |

- Pages:
  - 4040: https://www.misumi.com.cn/vona2/detail/110310152909/
  - 4040 special: https://www.misumi.com.cn/vona2/detail/110310158579/
  - End caps: https://www.misumi.com.cn/vona2/detail/110310156689/
  - Spacer blocks: https://www.misumi.com.cn/vona2/detail/110310158039/
- Finish: clear anodised [E for the Misumi economy line; Hengfeng says sandblasted and anodised].
- CAD: Misumi China offers per-part-number CAD downloads on the detail page [E: standard for vona2 pages, not opened].
- **Brackets, T-nuts and end caps:** use the same Misumi China economy European slot-8 range: corner brackets, M6 drop-in and sliding T-nuts, and end caps. I could not confirm the exact codes [?]. Choose them in the configurator next to the profiles so the slot fits.

### Alternative: Nanjing Hengfeng (南京恒丰) HF-8-4040B, direct from the extruder

- Slot 8 (8.2), wall 2.5, centre Ø6.8, 1.95 kg/m, Ix = Iy = 9.7 cm⁴, 6063-T5, sandblasted and anodised [C].
- Page: https://www.hf-alu.com/product/156.html
- Price on request.
- 4080 and 40160 data were not read [?].
- For brackets and T-nuts there are generic AliExpress kits labelled "4040 slot 8" (corner bracket 40, M6 drop-in T-nut). Check the slot on the first delivery.

**Column check [E]:**
- 40160 at about 6.5 kg/m × 1.9 m ≈ 13 kg.
- layout.py should check its bending under 2 m/s² X acceleration with the head cantilevered 245 mm. A 80160 profile is the fallback if it deflects more than about 0.3 mm.

---

## 3. Linear guides

| Axis | Recommended | Qty [E] | Key data |
| --- | --- | --- | --- |
| X top and bottom | HIWIN HGR15R rail + HGH15CA block (Taiwan) | 2 rails × 2.0 m, 4 blocks | see below |
| Z (on the column) | HIWIN HGR15R + HGH15CA | 2 rails × 1.9 m, 4 blocks | as for X |
| Y (telescopic) | HIWIN MGNR12 + MGN12H | 4 rails × 250 mm, 4–6 blocks | see below |
| Hatch shutter | HIWIN MGNR12 + MGN12C/H | 2 rails × 300 mm, 2 blocks | — |

**HGH15CA block [C, HIWIN page / TraceParts]**
- H 28, H1 4.3, N 9.5, W 34, B 26, B1 4, C 26, L1 39.4, L 61.4, K1 10, K2 4.85, G 5.3.
- Mounting M4 × 5. Mass 0.18 kg.
- Load ratings:
  - Current HIWIN page: C 14.7 kN, C0 23.47 kN.
  - Older catalogue: C 11.38 kN, C0 16.97 kN [C, both seen].
  - Either is more than 20× the real load.

**HGR15R rail [C]**
- WR 15, HR 15, D 7.5, h 5.3, d 4.5 (M4 screws), P 60, E 20.
- 1.45 kg/m.

**MGN12H block [C]**
- H 13, H1 3, W 27, B 20, B1 3.5, C 20, L1 32.4, L 45.4, M3, 0.05 kg.
- C 3.72 kN, C0 5.88 kN.

**MGNR12 rail [C]**
- 12 × 8, P 25, M3 × 8.

**CAD and catalogue**
- STEP: TraceParts "HIWIN HGH15CA" (https://www.traceparts.com/en/product/hiwin-technologies-corp-hgh15ca?Product=90-03042020-037166), and hiwin.com.tw / hiwin.de per part number.
- HG catalogue PDF: https://www.lm76.com/HG-Series-Catalog_opt.pdf

**Price and sourcing**
- Damen CNC (NL), ref price: HGR15R €88.00/m excl. VAT and HGH15CA €35.00 each [C]. https://www.damencnc.com/en/hiwin-profile-rails-hgr15r-price-m-incl-green-caps/a377
- Asian sources: RobotDigg (Shanghai) sells HGR15/HGR20 rails and carriages (https://www.robotdigg.com/product/1122/), and made-in-china sellers list genuine HIWIN. Prices were not read [?].
- Genuine MGN12H: about US$29–34 per block on eBay listings [C, ref price].
- **Watch out:** many AliExpress "HIWIN" rails are copies. Buy X and Z from an authorised dealer. Clones are fine for Y and the hatch.

**Alternatives**
- PMI MSA15S (Taiwan): about 28 / 34 / 56.3 mm [E, unverified].
- HGR20 + HGH20CA: H30 W44 L77.5, C 27.1 kN [C]. Only needed if the column bending check fails.

---

## 4. Drives

### X (anti-racking)

**Layout [E]:**
- One motor sits at one end of the frame, on the frame, so it does not move.
- It drives a vertical Ø20 mm steel common shaft about 1.9 m long, carried in UCFL204 bearings.
- The shaft carries a top and a bottom HTD5M 15 mm, 20T drive pulley.
- Idlers sit at the far end.
- The column is clamped to both belts, so top and bottom stay in step.

Shaft windup: GJ/L ≈ 653 Nm/rad, so at 0.4 Nm it twists about 0.6 mrad. That is 0.01 mm at the pulley, negligible [E].

| Part | Recommended | Data |
| --- | --- | --- |
| Belt | HTD5M, 15 mm wide, PU with steel cord, open length (Chinese, e.g. AliExpress item 3256803280867134; FENOQ) | 2 × about 4.2 m [E]. Price not read [?] |
| Drive pulley | Misumi economy C-HTPA20S5M150-A-P8 style | S5M 20T, PD 31.83, OD 30.87, bore 8 [C]. **S5M is not HTD5M**: buy belt and pulleys in the same profile. Either all S5M (Misumi belt + pulley + clamp plates TBCS-S5M150 / TBCK-S5M150 [C]) or all HTD5M (Chinese 20T HTD5M 15 mm pulley, bore 20 for the shaft). Recommendation: **all S5M from Misumi China**, because the clamp plates exist |
| Idler | Misumi S5M idler for 15 mm belt [?, code not confirmed] | — |
| Shaft bearings | UCFL204 2-bolt flange unit, 20 mm bore (NTN Japan, or a Chinese copy) | Housing 113 × 60, bolt spacing 90 [C, SNR catalogue figures for the same ISO unit]. About US$8–15 each [E]. 2 pcs |
| Motor-to-shaft coupling | Misumi economy clamping jaw coupling E-LMPJC, D40 L66, 8 mm to 20 mm | The series exists with D40 L66 [C]. The exact bore-pair code is not confirmed [?]. Same size off the shelf: VXB D40-L66 20-8 mm (Amazon) [C] |

**X torque check [E, numbers from the brief's targets]**
- Moving mass: about 30 kg. That is the column 13 kg + carriage and head 6 kg + bin 3 kg + Z motor 1.1 kg + blocks, chain and fixings about 7 kg.
- Force: F = 30 × 2 m/s² + friction and belt drag about 15 N ≈ **75 N**.
- Pulley: 20T S5M/HTD5M, r = 15.9 mm.
- Load torque: 75 × 0.0159 ≈ **1.19 Nm**. Adding rotor and shaft inertia (+0.04 Nm) gives about **1.23 Nm**.
- Speed: 0.6 m/s ÷ (20 × 5 mm) = 6 rev/s = **360 rpm**.
- Motor: 23HS45-4204D-E1000 on a CL57T at 48 V gives about 2 Nm at 360 rpm [E: typical 3 Nm closed-loop curve, **curve not read**].
- Safety factor ≈ **1.6**. With the optional Z counterweight, the mass rises to about 37 kg, giving about 1.42 Nm and a safety factor of about 1.4. In that case run X at 1.5 m/s², or gang two X motors in FluidNC.

### Z (vertical; brake, counterweight optional)

**Layout [E]:**
- An S5M 15 mm belt runs along the column; the carriage is clamped to it.
- The motor sits at the column foot with a 2:1 stage (15T → 30T S5M, or 20T → 40T).
- The motor brake holds the carriage on power loss.

**Z torque check [E]**
- Moving mass: about 10 kg (carriage, theta ring, head, Y stage, bin 3 kg).
- Force: F = 10 × (9.81 + 2) + 5 ≈ **125 N**.
- Torque at a 20T pulley: 125 × 0.0159 = **1.99 Nm** at 300 rpm for 0.5 m/s.
- With 2:1 reduction: about **1.05 Nm at 600 rpm** at the motor (including about 5 % loss).
- Motor: 23E1KBK20-20 (2 Nm holding) gives about 1.2–1.4 Nm at 600 rpm at 48 V [E, **curve not read**]. Safety factor only about 1.2.
- **With a 7 kg counterweight** (cable over a top pulley, running behind the column):
  - F ≈ 17 × 2 + 3 × 9.81 + 5 ≈ 68–73 N.
  - That is about 0.58 Nm at the motor, a safety factor of about 2.
- **Recommendation:** 2:1 reduction plus a counterweight of about 5–7 kg. The other way out is a slower Z acceleration (1 m/s²): 115 N, about 0.97 Nm, still marginal.

### Y (reach stage)

- A standard single-stage module such as FUYU FSL40 is longer than its stroke plus its carriage. Retracted, it would stick out of the sweep circle.
- The pull stroke is about 245 mm (bin depth 205 + 40).

**Recommended: custom two-stage telescopic (doubling) stage [E]**
- 2 levels of MGNR12 rails.
- Each level is about 215 mm long, so it fits the head plate when retracted.
- Each stage gives about 215 − 45 (block) − 10 ≈ 160 mm, so the total is about 320 mm, more than the 245 needed.
- The upper stage runs at twice the lower stage's speed through a fixed-belt doubling loop: GT2 6 mm belt, 20T GT2 pulleys and idlers, generic.
- Motor: NEMA 17 closed-loop (StepperOnline 17E1K-07 class, 0.72 Nm) with a CL42T-V41 driver.
- The hook finger is lifted by the gripper servo (section 7).
- The load is tiny: 3 kg sliding with μ ≈ 0.3 gives about 9 N.

### Theta

- The pinion (14T, m2) drives the external teeth of the ring (105T): ratio **7.5:1** [E].
- The head and bin have about 0.07 kgm² of inertia [E].
- For a 180° move in 1 s, α ≈ 12.6 rad/s², so torque ≈ 0.9 Nm at the ring, or 0.12 Nm at the motor.
- A NEMA 17 closed-loop motor (0.72 Nm) is ample [E].
- Homing: slot sensor plus a flag (section 7).
- Cables cross the joint in a loose spiral, which is fine for a 270° range.

---

## 5. Motors and drivers (StepperOnline, China)

| Axis | Motor | Key data | Price |
| --- | --- | --- | --- |
| X | **23HS45-4204D-E1000** NEMA 23 closed loop | 3.0 Nm, 4.2 A, 0.82 Ω, 3.6 mH. Body 57 × 57, length **135 mm** (spec list) or 138 (drawing table). Shaft Ø8 × 21 with a 15 mm D-cut. Encoder 1000 PPR differential. IP40 [C] | £28.46 (1+) [C] |
| Z | **23E1KBK20-20** NEMA 23 closed loop with brake | 2.0 Nm, 5.0 A, 0.4 Ω, 1.8 mH. Body length **137.5 mm** including the brake. Shaft Ø8 × 21, D-cut 15. 1.06 kg. Brake 24 V, 2.0 Nm, 4 W, 0.16 A, 50 ms. Encoder 1000 PPR [C] | £72.81 (1+), China warehouse [C] |
| Y, theta (and hatch) | **17E1K-07** class NEMA 17 closed loop, 0.72 Nm, 2 A | Body about 60 mm [E: listing titles say 60 mm, one says 80 mm]. Full specs not read [?] | Sold as kit 1-CL42T-P07-V41 [C, name]. Price not read [?] |

Drivers:
- **CL57T-V41**: 0–8 A, 24–48 VDC, for X and Z. £28.75 [C]. https://www.stepperonline.co.uk/closed-loop-stepper-driver-v4-1-0-8-0a-24-48vdc-for-nema-17-23-24-stepper-motor-cl57t-v41.html
- **CL42T-V41**: 0–3 A peak, 24–48 VDC, for Y, theta and the hatch.
  - Pulses up to 200 kHz.
  - 5 V or 24 V logic, selectable; **default 24 V, set it to 5 V for the PiBot outputs**.
  - About 220 g.
  - £28.75 [C]; dimensions not listed.
  - https://www.stepperonline.co.uk/closed-loop-stepper-driver-v4-1-0-3-0a-24-48vdc-for-nema-11-14-17-stepper-motor-cl42t-v41.html

Motor links:
- 23HS45-4204D-E1000: https://www.stepperonline.co.uk/nema-23-closed-loop-stepper-motor-3-0nm-424-83oz-in-encoder-1000ppr-4000cpr-23hs45-4204d-e1000.html
- 23E1KBK20-20: https://www.stepperonline.co.uk/p-series-nema-23-closed-loop-stepper-motor-2nm-283-28oz-in-with-electromagnetic-brake-23e1kbk20-20.html
- Datasheet and STEP: on each product page's download tab. The omc-stepperonline.com copies of these pages refused automated reads (403), so the CAD links are not confirmed [?].

**Gap:** StepperOnline has no 3 Nm closed-loop NEMA 23 with a brake. The braked ones are 1.2 and 2 Nm. That is why Z uses a 2:1 reduction.

**Alternatives**
- Leadshine (China) CS-M22331-L:
  - 3.1 Nm, 105 mm body, Ø8 shaft, 1000-line encoder, no brake [C].
  - Braked versions CS-M22313B and CS-M22323B are special order [C].
  - Page: https://www.leadshine.com/product-detail/CS-M22331-L.html
- JMC (China) iHSS57-36-20:
  - Integrated motor and driver, 2 Nm, 36 V, 108.5 mm [C].
  - Page: https://www.jmc-motor.com/product/list/42.html
- **For more Z margin without a counterweight:** run the 23HS45 (3 Nm) on Z with a separate spring-applied brake. I did not find an Asian 57-flange add-on brake with a part number [?].

---

## 6. Slewing bearing (theta)

### Recommended: 011-series external-gear four-point ball slewing ring, size 011.10.150 (generic Chinese, e.g. Haounlai, BAISULI)

| Field | Value |
| --- | --- |
| Dimensions | ID 100 × OD 214 × H 30 mm [C, listing title] |
| Gear | Module 2, 105 teeth [C, listing], so tip diameter about 214 [E] |
| Mounting holes | Inner and outer rings drilled or tapped (listings offer "threaded hole" versions). Pitch circle diameter (PCD) and hole count **not confirmed** [?]. Ask the seller for the drawing before modelling |
| Material and finish | 50Mn or 42CrMo steel, black oxide or plain [E] |
| Mass | About 3–4 kg [E] |
| Price | About US$60–120 [E]. The listings would not load (503) |
| Link | AliExpress listing with sizes 011.10.100 to 011.20.200: https://www.aliexpress.us/item/3256804190953378.html |
| CAD | None from the sellers. Model from the seller's drawing |

Why 150 and not 100:
- The ratio with a 14T m2 pinion is 7.5:1.
- The wider ball circle takes the overturning moment better. Bin 3 kg at about 0.25 m plus the Y stage gives about 10 Nm.
- The 214 OD still fits inside the 285–299 mm sweep.

**Smaller option: 011.10.100**
- ID 65 × OD 144 × H 22 mm, module 2, 70 teeth [C, Amazon listing title].
- Ratio about 5:1 with a 14T pinion.

**EU fallback: igus PRT-01-30-TO (Germany)**
- Aluminium with iglidur J; outer gear module 2 to DIN 3967 [C].
- PRT-01-30 is OD 100, ID 30 [C].
- Lighter and quieter, with a full STEP file on igus.com.
- Use it only if the steel ring's backlash or weight is a problem.

---

## 7. Gripper actuator and sensors

| Function | Recommended | Data | Price |
| --- | --- | --- | --- |
| Hook finger lift | **Feetech FT5330M** PWM servo (Shenzhen Feetech) | 55 × 20 × 43 mm, about 67 g, 35 kg·cm at 7.4 V, 0.192 s/60°, metal gears, aluminium middle case [C]. FluidNC drives it as an RC servo | about US$19–21 retail (RobotShop US$20.96) [C] |
| Homing X, Z, theta, Y; hatch shutter end stops | **Omron EE-SX672** slot sensor (Japan), NPN | About 26 × 22.2 × 6.4 mm, 5 mm slot [C]. US$13–41 depending on seller [C]. 6 pcs | — |
| Bin on head plate | **Omron E3Z-B61** retro-reflective sensor for transparent objects, with E39-R1S reflector | 500 mm range, minimum 80 mm [C]. NPN | about US$60–90 [E] |
| Object in the hatch tray (not safety) | **Benewake TF-Luna** ToF (China) | 0.2–8 m, 35 × 21.25 × 12.5 mm, under 5 g, 3.7–5.2 V, UART or I2C [C] | about US$20–25 [E] |
| Hatch personnel safety | Type 4 light curtain, 14 mm resolution, about 150 mm protected height (Akusense BKL/BML, Shenzhen; or sztcjd SLC) | **Not chosen** [?] | about US$150–300 [E] |

- Feetech FT5330M: https://servodatabase.com/servo/feetech/ft5330m (specs) and https://www.robotshop.com/products/feetech-180-degrees-digital-servo-74v-35kg-cm-ft5330m
- **Note:** FluidNC cannot read the TF-Luna's UART directly. Either use the TF-Luna's switching-output mode (needs checking [?]) or read it from a small ESP32 helper. The real safety function belongs to the light curtain and the safety relay, not the ToF.

---

## 8. Cable chains

| Axis | Recommended | Size | Length [E] |
| --- | --- | --- | --- |
| X | uxcell R55 open-type plastic chain, 25 × 50 mm (inner H × W), black (Chinese seller) | R55 [C] | about 1.3 m |
| Z | same chain | R55 | about 1.3 m |
| Y and head | Generic 10 × 15 mm R18–R28 nylon chain | — | about 0.5 m |

- Price: about US$15–25 per m [E].
- Link: https://www.amazon.com/uxcell-Plastic-Cable-Carrier-Chain/dp/B01LXNJ7NI
- A 25 × 50 chain carries:
  - Z motor and encoder (2 cables)
  - brake
  - Y and theta motors and encoders
  - servo, sensors, light curtain

  That is about 10 cables. Use a 25 × 57 version if a fill check shows it is tight.
- **Alternative:** a Chinese 18 × 37 mm R38/R48 bridge chain (uxcell, SING F) for a smaller look.
- **EU fallback:** igus E2C.15 (inner height 14.9, widths 10–50, R 28–75). Only for its STEP files. E2C.15.10.028.0 is about US$35 [C]; the 30-wide part number is not confirmed [?].

---

## 9. Controller, power, E-stop

| Item | Recommended | Data | Price |
| --- | --- | --- | --- |
| Controller | **PiBot FluidNC/grblHAL ESP32-S3 6+1 Axis V5.88 Ultra** (PiBot Electronics, China [C, Tindie says designed in China]) | 6 × 5 V step/dir/enable outputs for external drivers. Input **12–24 V, never more than 24 V**. 10 opto inputs (NPN or dry contact only). 2 MOSFET outputs, 500 mA. Relay. PWM and 0–10 V. RS485 Modbus. 146.5 × 87 mm [C] | US$69.99 [C] |
| Motor supply | **Mean Well LRS-350-48** (Taiwan) | 48 V, 7.3 A. 215 × 115 × 30 mm, case 207A [C] | about US$29–44 [C, several sellers] |
| Logic, brake and sensor supply | Mean Well LRS-150-24 (24 V, 6.5 A) | About 159 × 97 × 30 mm [E, **not checked**] | about US$20–25 [E] |
| E-stop | **IDEC XW1E-BV402MFR** (Japan), Ø40 red mushroom, push-lock and turn-reset, 2 NC, Ø22 mounting hole [C] | — | US$36.63 (Standard Electric Supply) to €50.31 (Bürklin) [C] |
| Safety relay | **Omron G9SE-201** (Japan), 24 VDC, 2 safety contacts + 1 auxiliary [C] | Takes the E-stop and the hatch light curtain. Drops the contactor that feeds 48 V to the drivers; the Z brake engages on loss of power | about US$200–280 [C] |
| Contactor, fuses, DIN terminals | Generic (Chint or Delixi, China) [E] | — | about US$60 [E] |

Links:
- PiBot V5.88 Ultra: https://www.pibot.com/cnc-laser-electronics/pibot-fluidnc-grblhal-esp32-s3-6-1-axis-cnc-controller-v5-88-ultra
- LRS-350-48: https://www.meanwells.com/products/mean-well-lrs-350-series-power-supply-lrs-350-48

Axis use [E]:
- X, Z, Y, theta and the hatch take 5 of the 6 step outputs; 1 is spare.
- The servo uses the PWM output.
- Inputs:
  - X, Z, Y, theta and hatch homing: 5
  - bin present: 1
  - hatch tray object: 1
  - driver alarm (wired-OR): 1
  - safety relay status: 1
  - That is 9 of 10.

**Alternative controller:** Bart Dring 6x CNC Controller (US, Tindie). US$75, 6 external driver connectors at 5 V, 8 inputs, 2 × 3 A MOSFETs [C]. Sold out at the time of reading.
- https://www.tindie.com/products/33366583/6x-cnc-controller-for-fluidnc-integrated-esp32/
- MKS DLC32 is 3-axis and was rejected.

---

## 10. Enclosure, hatch, feet, light

| Item | Recommended | Data | Price |
| --- | --- | --- | --- |
| Outer panels (back of walls, roof, sides) | **Alucosuper** (China) PE aluminium composite panel, 3 mm, 0.21 mm skins, white/white [C, made-in-china listing] | Sits in the slot with a slot-8 panel strip | about US$8–12/m² ex-works [E]. About 14 m² |
| Viewing / service door at the far end, plus a strip window | **Takiron PC1600** clear polycarbonate (Japan), 4 mm [C, product line] | https://www.tkci-plate.jp/en/product/pc1600/ | Price not read [?]. About US$40–60/m² [E] |
| Panel seal | Slot-8 soft PVC flat seal / panel strip for 40-series European profile (Chinese, Amazon / RM Components) [C, exists] | Takes 3–4 mm panels | about US$10 per 10 m [E] |
| Hatch | **Vertical sliding shutter**: 4 mm PC on 2 × MGNR12 (section 3), moved by GT2 belt + NEMA 17 closed-loop (6th axis), 2 slot sensors. Opening about 260 W × 130 H at about 1000 mm [E] | Jiecang JC35L linear actuators (12/24 V, 50–400 mm stroke) [C] were rejected: too bulky and slow | parts in other lines |
| Levelling feet | **M8 levelling feet** with Ø60 nylon pad, screwed straight into the tapped Ø6.8 core of the 4040 posts. M12 feet would need a foot plate. 6–8 pcs | Generic (Misumi China 脚杯 or AliExpress) [E] | about US$3–6 each [E] |
| LED light | **BTF-Lighting FCOB 24 V, 4000 K, 480 LED/m, 8 or 10 mm, CRI 90+** (China) [C] | In aluminium channels on the roof, along each wall | about US$15–25 per 5 m [E] |

---

## Total cost (rough)

| Line | US$ [E] |
| --- | --- |
| 1. Bins: about 440 × F3 at about US$3.5 | 1,500 |
| 1. Shelf strips (sheet metal) + printed stops | 500 |
| 2. Extrusion (about 40 m 4040, 4 m 4080, 2 m 40160) + brackets, T-nuts, caps | 450 |
| 3. Guides: HGR15 about 7.8 m + 8 HGH15CA (genuine) | 900 |
| 3. Guides: MGN12 for Y and the hatch | 120 |
| 4. Belts, pulleys, idlers, Ø20 shaft, UCFL204 × 2, coupling, clamp plates, GT2 parts, counterweight | 300 |
| 5. Motors and drivers: X 3 Nm + CL57T; Z 2 Nm brake + CL57T; 3 × NEMA 17 CL + CL42T. About £305 | 390 |
| 6. Slewing ring + pinion | 110 |
| 7. Servo, 6 slot sensors, E3Z-B61, TF-Luna, light curtain | 420 |
| 8. Cable chains + cables | 180 |
| 9. PiBot, 2 PSUs, E-stop, G9SE, contactor, DIN parts | 500 |
| 10. ACP, PC, seals, feet, LED, hatch frame | 450 |
| **Total** | **about US$5,800** (range about US$4,500–7,500) |

Assumptions:
- Quantities are my estimates before layout.py.
- Exchange rates (rough, not checked):
  - 1 GBP = 1.27 USD
  - 1 EUR = 1.08 USD
  - 1 CNY = 0.14 USD
  - NT$1 = 0.031 USD
  - 1 JPY = 0.0067 USD
- **Not included:**
  - freight to Europe (long extrusions and ACP are bulky)
  - VAT and import duty
  - custom machined parts (head plate, carriage plates, column brackets)
  - 3D printing filament
  - wiring labour
  - spares
- The bins (26 %) and the genuine HIWIN rails (16 %) dominate.
  - Chinese rail copies would save about US$600, with a precision risk on X and Z.
  - Sakae bins would add about US$2,000.

---

## Open issues (to close before modelling, in this order)

1. **Buy 2 F3 drawers (2 brands).** Measure the outer and inner dimensions, the handle lip depth, the label slot, the bottom flatness and the material. Check whether the drawer pulls fully out of its shell. Everything else depends on this.
2. **HIWIN load ratings** differ between the old catalogue (11.38 kN) and the current page (14.7 kN). Either is far above the load. Model from the current catalogue.
3. **Torque curves:** the 23HS45-4204D-E1000 at 360 rpm and the 23E1KBK20-20 at 600 rpm (48 V) are estimated, not read. Get the PDFs from StepperOnline. The omc-stepperonline.com site blocked automated reads.
4. **Z:** no 3 Nm braked StepperOnline motor exists, so the plan is 2:1 plus a counterweight. Decide whether a counterweight is acceptable in the look.
5. **Undercut width** of the slot, and the exact codes for the Misumi China economy slot-8 brackets and T-nuts: pick them in the configurator.
6. **Slewing ring:** the mounting-hole drawing (PCD, count, thread) must come from the seller.
7. **Light curtain** for the hatch: not chosen. TF-Luna switching mode not confirmed.
8. **PiBot:** maker in China, legal entity unknown. It needs a 24 V supply and drivers set to 5 V logic.
9. **Head offset of about 245 mm** from the column loses X reach at one end, and the column bending is unchecked. layout.py must check both.
10. **S5M vs HTD5M:** pick one belt profile for X and Z. S5M is recommended because Misumi sells matching clamp plates.
