# Sources and assumptions: Video 001

Status markers: **[sourced]** = published figure (verify the link before publishing),
**[derived]** = computed from sourced figures, **[ASSUMPTION]** = a modelling choice, stated as such on screen.

| Quantity | Value used | Status | Source / reasoning |
|---|---|---|---|
| Global data-centre electricity, 2024 | ~415 TWh (~47 GW average) | [sourced] | IEA, *Energy and AI* (2025) |
| Data-centre electricity growth | ~15%/yr | [sourced] | IEA projects ~945 TWh by 2030 (roughly doubling) |
| AI power in 2026 (model start) | 50 GW | [ASSUMPTION] | Rounded from the IEA 2024 figure |
| Share of that power doing useful AI FLOPs | 30% | [ASSUMPTION] | Not all DC power is accelerators at peak |
| Chip efficiency today | 1.4 × 10¹² FLOP/J | [derived] | NVIDIA H100 SXM: ~989 TFLOP/s dense BF16 at 700 W TDP (NVIDIA datasheet) |
| Efficiency doubling time | ~2.6 years | [sourced] | Koomey et al.; post-2000 slowdown of "Koomey's law" |
| Algorithmic progress | compute needed halves every ~8 months | [sourced] | Ho et al., "Algorithmic progress in language models" (Epoch AI, 2024), 95% CI ~5–14 months |
| World electricity generation | ~30,000 TWh/yr (~3.4 TW average) | [sourced] | Ember Global Electricity Review / IEA (2023–2024 data) |
| Landauer limit at 300 K | k·T·ln 2 ≈ 2.87 × 10⁻²¹ J per bit erased | [derived] | Landauer (1961); Bérut et al., *Nature* 483 (2012), experimental confirmation |
| Efficiency ceiling | 10¹⁷ FLOP/J | [ASSUMPTION] | ~1,000 bit erasures per FLOP at the Landauer limit ≈ 3.5 × 10¹⁷; rounded down |
| Algorithmic ceiling | ×1,000,000 | [ASSUMPTION] | Deliberately generous |
| AI power ceiling (main) | 10% of today's world electricity (~340 GW) | [ASSUMPTION] | Variants: 100% |
| Max growth of AI power | 40%/yr (variant 20%/yr) | [ASSUMPTION] | Construction, grid connection and permitting limit |
| AI matches human research workforce at | ×100 today's compute | [ASSUMPTION] | **The number nobody knows**: swept 10 → 100,000 in fig3 |
| Brain compute | 10¹⁵ FLOP/s (range 10¹³–10¹⁷) | [sourced] | Carlsmith, "How Much Computational Power Does It Take to Match the Human Brain?" (Open Philanthropy, 2020) |
| Brain power | ~20 W | [sourced] | Standard physiology figure (~20% of resting metabolism) |
| Sunlight intercepted by Earth | ~1.73 × 10¹⁷ W | [sourced] | Solar constant × Earth cross-section |

## Key toy-model results (from `sim/out/results.json`)

| Scenario | "Infinity" | Plateau (99%) | Ceiling vs all human brains |
|---|---|---|---|
| Pure feedback, no physics | early 2029 | n/a | n/a |
| No feedback (trends continue) | never | n/a (still growing) | ~10⁷ by 2066 |
| Feedback + physics (main) | never | ~2044 | ~10⁹ |
| … AI gets 100% of grid | never | ~2050 | ~10¹⁰ |
| … slow build-out (20%/yr) | never | ~2057 | ~10⁹ |

Pure-feedback singularity year vs the unknown "×N" assumption:
×10 → 2027.6 · ×30 → 2028.4 · ×100 → 2029.2 · ×300 → 2029.9 · ×1,000 → 2030.7 · ×10,000 → 2032.3 · ×100,000 → 2033.9

**Caveat stated in the video:** "effective compute" ≠ intelligence; the brain-compute estimate spans four orders of magnitude.
