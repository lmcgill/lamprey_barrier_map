# Sea lamprey lowermost barrier map

Interactive map of Great Lakes streams with and without the lowermost barriers that limit sea lamprey. The finished map is one self-contained file, `index.html`, ready for GitHub Pages and for embedding in ArcGIS StoryMaps.

## Publish the map

1. Push this folder to a GitHub repository.
2. In **Settings > Pages**, choose **Deploy from a branch**, then `main` and `/ (root)`.
3. Open `https://YOUR-USERNAME.github.io/YOUR-REPO/`.
4. In StoryMaps, add an **Embed** block and paste that address.

`.nojekyll` tells GitHub to serve the files as they are.

## What is here

| Path | Contents |
|---|---|
| `index.html` | The finished map |
| `web/template.html` | Page source: layout, styles, wording and map code, without the data |
| `pipeline/` | Python scripts that build the map and the spreadsheet |
| `data/inputs/lowermost-barriers.xlsx` | GLFC lowermost barriers spreadsheet (sheet "Barriers 8_4_2022") |
| `data/layers/` | Barrier, dam, shoreline, island, basin and state layers, downloaded December 21-22, 2026 |
| `data/processed/` | Packed map data that goes into the page |
| `outputs/lowermost-barrier-differences.xlsx` | Comparison spreadsheet |

The stream lines and network (about 500 MB) are not included. Step 1 downloads them.

## Change only the wording, colors or pop-ups

Edit `web/template.html`, then run:

```bash
python pipeline/07_pack_html.py
```

This takes a few seconds and needs no downloads or packages. Edit the template, not `index.html`, which is overwritten each time.

## Rebuild everything

Built with Python 3.13. Needs about 2 GB of disk space.

```bash
pip install -r requirements.txt
python pipeline/run_all.py
```

The download depends on your connection; the other steps took about 8 minutes in testing. Excel fills in the spreadsheet formulas when you open it.

Use `--from N` to restart at step N. Files that are already downloaded are skipped; delete them to fetch newer versions.

| Step | Script | What it does |
|---|---|---|
| 1 | `01_download.py` | Downloads the input layers |
| 2 | `02_load_network.py` | Combines the stream batches |
| 3 | `03_snap_fallback.py` | Finds a backup stream segment for each barrier |
| 4 | `04_trace_barriers.py` | Places barriers and dams on streams and traces upstream |
| 5 | `05_lake_drainage.py` | Keeps streams that drain to a Great Lake |
| 6 | `06_build_map.py` | Applies the stopping rules and packs the map data |
| 7 | `07_pack_html.py` | Writes `index.html` |
| 8 | `08_upstream_dams.py` | Lists every dam above each barrier |
| 9 | `09_write_spreadsheet.py` | Writes the comparison spreadsheet |

Shared code: `project.py` (folders), `network.py` (stream network and tracing), `lakes.py` (shorelines), `match_dams.py` (All Dams matching).

## Rules the map follows

- **Pop-up values** come only from the GLFC spreadsheet.
- **Traces** go upstream from each lowermost barrier and stop at a dam in the Sea Lamprey Upstream Barriers layer, or at another lowermost barrier.
- **All Dams layer:** a dam from this layer is the next barrier only where the spreadsheet's length to the next barrier closely matches it. The pop-up says so.
- **Added by hand:** Cooke, Hardy, Hodenpyl, Four Mile and Buchanan dams are in neither layer. They are listed near the top of the `FIVE` block in `06_build_map.py`.
- **Oswego River Lock 3:** stops at Lower Fulton Dam from the All Dams layer, although its length is a looser match.
- **Ogoki River:** kept on the map and drawn as still behind a barrier.
- **Streams that never reach a Great Lake** are not drawn.

## Known limits

- The next barrier upstream does not necessarily block sea lamprey. The dam layers were not assessed for passage, and some dams may be breached or removed.
- Several All Dams matches are ponds beside the river, not dams on it (for example Harpersfield, Caro, Wakeman and Medina).
- Drawn lengths can differ from pop-up lengths. `outputs/` lists the differences.
- Blue means no lowermost barrier downstream. It does not mean sea lamprey are present or can reach the stream. Waterfalls are not included.
- Eight barriers have no upstream trace. Two creeks are excluded by row number (`NOT_TRACED` in `06_build_map.py`), and the Oswego rule also uses a row number, so check both if the spreadsheet's row order changes.

## Sources

All layers come from the ArcGIS server `services.arcgis.com/uHAHKfH1Z5ye1Oe0`.

- High Resolution NHDPlus Flowlines for the Great Lakes Basin (Great Lakes Aquatic Habitat Framework; U.S. Geological Survey, U.S. EPA)
- NHD Flowlines Great Lakes Topology v2
- Sea Lamprey Lowermost Barriers
- Sea Lamprey Upstream Barriers (item `44ba6c284aa74c3f8638fdae2a768f69`)
- Great Lakes All Dams Public (item `f8898283a368459ab477109233e3ea0e`; its item page lists no source or license)
- Great Lakes shorelines, islands, basin, and states and provinces
- Lowermost barriers spreadsheet: Great Lakes Fishery Commission, https://www.glfc.org/pubs/slcp/lowermost-barriers.xlsx
- Hrodey, P.J., et al., 2021. Evolution of the sea lamprey control barrier program: The importance of lowermost barriers. *Journal of Great Lakes Research* 47, S285-S296. https://doi.org/10.1016/j.jglr.2021.10.006

Confirm reuse terms and preferred credit with GLFC and GLAHF before making the repository public. No license file is included.

The code was written with Claude (Anthropic).
