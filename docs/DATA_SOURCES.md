# Original measurement sources

The repository is designed to provide attribution, acquisition instructions, hashes, executable code and authorized derived evidence. It intentionally does not republish original third-party measurement archives. The following links originate in the V96 Focused source record; consult current provider terms and cite the original record for each acquisition.

| Source | Original deposit | Scope in V96 Focused |
|---|---|---|
| Fantetti et al., Imperial/PoliTO | https://doi.org/10.17632/gy587m7gx7.1 | Metallic-contact measurements; V91, S32 and V96D/E use the 40 specified original PoliTO MAT arrays. Original file/array hashes and provider paths are included in replay registers. |
| Paronesso and Lignos, EPFL | https://doi.org/10.5281/zenodo.4544314 | Damper records, conditional signed-work interval replay V90. |
| Messina and Miranda, Stanford | https://doi.org/10.17632/hdgjw2xpf5.1 | Independent historical estimation program; not a raw replay supplied in this stage. |
| EUCENTRE felt records | https://doi.org/10.60756/euc-ubsy26g318 | Separate recorded felt-contact evidence; no raw files included. |
| ARTS Laboratory | https://github.com/ARTS-Laboratory/Dataset-Friction-Damper-with-Backlash | Original backlash records; separate established replay entrypoint in earlier repository. |
| Wangenheim, Hannover | https://doi.org/10.25835/66r5bbkq | Separate friction recordings and historical comparisons. |
| Hell Bridge | https://doi.org/10.5281/zenodo.14632942 | Separate scalar acceleration witness transfer. |
| LUMO | https://doi.org/10.25835/0027803 | Separate scalar acceleration witness transfer. |
| Skrede, NTNU | https://doi.org/10.5281/zenodo.11096791 | Separate research-only metrological diagnostic; not a calibrated bound for PoliTO. |
| Nitsche, Kumme and Tutsch, PTB | https://doi.org/10.7795/720.20181105 | Separate research-only dynamic characterization; no full dynamic uncertainty budget. |

The earlier repository at https://github.com/shaikhamalkawi-ux/friction-hysteresis-reconstruction is preserved, not overwritten. Its earlier ARTS entrypoint is pinned to commit a81b25d8c657aa29717652fee33f2c5156d705f6 in V96 Focused. The staged new code does not supersede that repository or claim the entire earlier estimation pipeline is public.

## Release-specific attribution and access

Fantetti, A.; Botto, D.; Schwingshackl, C.; Zucca, S. (2024). Dataset of contact parameters and hysteresis loops from a round robin test for nonlinear dynamic analysis, Mendeley Data V1, https://doi.org/10.17632/gy587m7gx7.1. Provider license: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), verified on the provider record on 2026-12-06. The included numeric tables are author-generated summaries or diagnostic outputs derived from that dataset; changes include masking, hypothetical perturbations, and computation of bounds, not altered provider files. Cite the original provider. EPFL's original article is CC BY 4.0, but the separate Zenodo dataset license was not verified at this release; detailed V90 ledgers are held. No third-party raw data are redistributed.

## Additional source-specific reproduction (V101, V103, V106)

| Source | Original version / DOI | Public companion scope |
|---|---|---|
| Bartels (2022) | https://doi.org/10.5281/zenodo.7178305 | Thermal indication stability; version-specific archived provider metadata lists CC BY 4.0. Original laser CSVs acquired separately. |
| FBG calibration carrier identity | https://doi.org/10.5281/zenodo.19915814 | Source identity checks only in R4; no FBG calibration values admitted or distributed. |
| Hinze and Zeh (2022) | https://doi.org/10.18419/DARUS-3003 | Version 1, 26 recorded-grid records; official record CC BY 4.0. Exact original MAT inputs acquired separately. |
| Marques (2019/2020) | https://doi.org/10.17632/y7jkjt9jjf.1 and https://doi.org/10.17632/y7jkjt9jjf.4 | V1 gain diagnostic and optional V4 lineage; V4 public record CC BY 4.0, V1 archived provider evidence records CC BY 4.0. No original data/software or detailed decision ledger distributed. |

Use the per-route READMEs and original source citations. This synchronization does not transfer any error budget, establish physical calibration or clear restricted original-data access. No original third-party raw files have been added.

## FBG incremental integral and cap-frontier companion (16 December 2026)

Violakis, G.; Vardakis, N.; Polygerinos, P. (2026), Zenodo v1, [10.5281/zenodo.19915814](https://doi.org/10.5281/zenodo.19915814). The preserved provider metadata records CC BY 4.0; the official file listing matches the retained source MD5. Appendix AW uses only `Load_Values.ods` from `Force_calibration_perpendicular.zip` for the numerical integral and cap analysis; separate indentation and angle inputs are optional structural checks, not paired calibration. [Exact input names and hashes](../reproduction/fbg_increment_frontier_v110/SOURCE.json) and [replay instructions](../reproduction/fbg_increment_frontier_v110/README.md) are provided. No original archive or workbook is redistributed. Derived ledgers are attributed to the source; no change to held EPFL, ETH or Skrede material.
