# Measurement Bounds Explorer v1.2.0

Guided, English-only, standalone HTML companion to the V108 / EP6 author-review baseline. This software update does not change the manuscript or the locked experimental results.

## Start here

Open `index.html` in a current desktop browser, or use [GitHub Pages](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/). No installation, account, remote scripts, fonts, or server are required. The application contains its exact rational arithmetic engine, example data, and downloadable XLSX workbook. External research links are optional and require a connection only when opened.

1. Choose an engineering question. The synthetic example is loaded and calculated automatically.
2. Edit the data and options or choose **Download Excel examples**. The workbook contains a ReadMe and seven task-specific input sheets. Import it directly using **Import Excel / CSV**; the matching sheet is selected automatically. The sheet selector also permits manual choice. Copy/paste cells from Excel if preferred. Preserve headers and native sample order.
3. Calculate again and read the result and assumptions. Export the exact JSON report or a CSV summary, or use Print / save PDF. JSON preserves exact rational strings; spreadsheet programs may automatically format CSV cells.

Use plain finite decimal values, not formulas, date/time cells, merged cells, or unsupported legacy XLS files. Blank cells represent missing samples only where allowed. Recent browsers supporting `DecompressionStream('deflate-raw')` can read ordinary compressed XLSX workbooks. If a workbook uses unsupported features, use plain CSV or pasted cells. Input and file-size limits protect responsiveness. Ambiguous structured-drift OR branches use the existing exact rational LP solver only for at most 12 retained samples; beyond the cap, or on unsuccessful verification, the application may return HOLD. LP branch count is not a bound on solution time.

| Task | Research basis | Output |
|---|---|---|
| Motion and joint decisions | P1, P3, P5, P6 | Sharp individual minima; verified common retained witness for independent intervals; all 20 monotone three-atom requests (including constants). |
| Signed integral bounds | P4 | Exact open/closed bounds, coherent attaining paths and edge-relaxation comparison. |
| Is the integral unique? | P2 | Missing-value coefficients and uniquely identified sampled integral if applicable. |
| Retained force witness | V65, restored in V108 | Observed sampled-peak lower bound; threshold reached or HOLD. |
| Common-grid information | V103 | Dense versus matched motion and dense-grid identifiability, on user-declared common native support. |
| Conversion-gain sensitivity | V105/V106 | Conditional threshold-family comparisons under two stipulated positive gains. |
| Indication stability | V101 | Selected-window envelope, common-center radius and optional nominal thermal correction. |

The last three diagnostic calculators are user-input demonstrations of selected equations, **not** full reproductions of the original provider-specific experiments. Archived source-specific Python routes remain linked and unchanged. No original provider measurements, private author-review manuscript, or restricted files are redistributed. The V65 browser example is the released synthetic fixture. See `docs/RESEARCH_COMPANION_V108.md` for the earlier synchronization receipt; its description of the v1.1 browser engine refers to that historical commit.

## Build and verify

`python build.py` or `python build_v12.py` regenerates the root, `docs/index.html`, and named-alias HTML files from `core.js`, `app_v12.html.in`, `app_v12.js.in`, the frozen workbook, JSON examples, and the published P6 truth table. The `core.js` bytes are unchanged from v1.1. `make_examples.py` is an optional workbook-authoring script (requires artifact_tool); rebuilding the HTML uses only Python's standard library and does not regenerate the workbook. To run the browser tests, install Playwright and Chromium, set `CHROMIUM_PATH` if needed, and run `python tests/test_app_v12.py`. The frozen result is `results/APP_V12_QA.json`.

QA: 7/7 example worksheet imports match built-in calculator outputs; XLSX download bytes match; CSV and Excel-cell paste work; exact finite tests cover 1,548 interval cases, 11,100 integer completions, 30,960 monotone-request evaluations and 200 open/closed integral-corner comparisons. Browser test context is offline; 0 external HTTP requests and 0 browser errors. Direct file navigation is blocked by the test host policy, so the exact HTML bytes were rendered through browser content loading instead. This is not a claim of field calibration, general mathematical priority, or unrestricted provider replay.

Prior v1.1 HTML is archived byte-for-byte as `docs/v1.1.0.html`, and v1.0 remains `docs/v1.0.0.html`. Older source code and tests remain in the repository; browser tests for prior versions should be run against their pinned historical commits, not the new guided interface. The archived v1.1 application retains the prior advanced diagnostics and editable table workflow.

## Display title update — 13 December 2026

The browser tab and main heading now use the full manuscript title. Only these two markup regions changed; embedded JavaScript, CSS, examples and the workbook are byte-identical. The original browser test receipt remains historical. See `results/APP_TITLE_UPDATE_QA.json` for the exact comparison. The existing named URL is preserved.
