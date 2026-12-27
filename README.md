# AI fiber planner

Turns a street map into a plan for a fiber-to-the-home (FTTH) network. It chooses where to dig, places the splitters, checks the signal, and exports an AutoCAD drawing and map files. Claude can change the plan from a plain request such as "Don't dig on Kimbark Street."

<img src="docs/plan.png" width="720" alt="The plan in QGIS: blue trenches along grey streets, 409 homes, 15 numbered splitters and the exchange">

## The example: 409 homes in Lafayette, Colorado

| | |
|---|---|
| Homes with enough signal | **409 of 409** |
| Trench along streets | **6,198 m**, 9% less than taking the shortest way to each home (6,809 m) |
| 1:32 splitters | **15** |
| Longest cable from a splitter to a home's street | **385 m** |
| Farthest home | 3.53 km of fiber, 24.4 dB loss with margin (limit 28 dB) |

My first version used the fewest splitters possible (13) and filled each one, so some homes were 1,320 m from theirs. Two more splitters and better grouping cut that to 385 m.

The trade-off: digging less makes some cables longer. The shortest way to every home would keep them all within about 1 km of trench from the exchange.

## Change the plan by asking

<img src="docs/kimbark.png" width="620" alt="The plan without Kimbark Street: the street is pink, cables go around it, and 19 homes without service are red">

> **Don't dig on Kimbark Street.**

The new plan goes around the street, but 19 homes lose service (red). The tool sends a warning with their numbers, so Claude can tell the user instead of only saying "done".

Claude never does the calculations. It chooses one of five MCP tools, and tested code does the work:

| Tool | What it does |
|---|---|
| `make_plan` | Makes a plan with the normal rules |
| `avoid_street` | Closes a street. If a name fits two streets, it asks which one |
| `set_rules` | Changes homes per splitter, or adds spare splitters |
| `compare_plans` | Shows what changed between two plans |
| `explain_problem` | Says why a home has no service |

### Does it do the right thing?

I wrote 30 requests, including unclear and impossible ones, and one in Hindi. Ten were for practice. The other 20, with their marking rules, were saved in Git before I ran them, and this is the first run:

**19 of 20 handled correctly** (Claude Opus 5.6)

| The request | Right |
|---|---|
| Can be done, or is a question about the plan | 12 of 12 |
| Is unclear, so it should ask | 2 of 3 |
| Can't be done, so it should say why | 5 of 5 |

The one it got wrong was "Make the network cheaper." It should have asked what matters most. Instead it tried several plans and recommended one, though it did say it had no prices.

This is a small test, run once. Results can change with another model or run. The requests are in [cases.py](cases.py), and each result is in [agent_results.json](agent_results.json). To run it again: `python evaluate.py exam` (needs Claude Code).

## How it works

1. **Map to graph.** Streets and homes come from OpenStreetMap. Each home joins its nearest street (GeoPandas, Shapely).
2. **Routes.** Starting at the exchange, it keeps joining the nearest home to what is already connected. This is a known shortcut for the Steiner tree problem, which is too slow to solve exactly at this size (NetworkX).
3. **Splitters.** It walks along the trench, tries the ways to cut the row of homes into groups of up to 32, and keeps the cuts that need the least fiber.
4. **Signal.** It adds the losses of the fiber, splitter, connectors and splices, plus a 3 dB margin, and compares them with the 28 dB limit of GPON class B+. The values and their sources are in [rules.json](rules.json).
5. **Files.** A DXF with a layer for each type of item, Shapefiles, a PDF and a material list.

<img src="docs/drawing.png" width="720" alt="The AutoCAD drawing, with a key and totals">

Sample files are in [example](example).

## Run it

Needs Python 3.12. On Windows:

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python export.py
.venv\Scripts\python show_map.py
```

The drawing and Shapefiles are saved in `output`. `show_map.py` makes `map.html`.

To use it with Claude Code, open this folder in Claude Code and allow the `fiber-planner` server. The settings are in `.mcp.json`; on Mac or Linux, change the command to `.venv/bin/python`.

Tests: `.venv\Scripts\python -m unittest`. They compare routes with the true best answer on small maps, use the MCP tools through a real client, and reopen the DXF and Shapefiles to check they match the plan.

## Limits

- This is a personal project, not a design for construction. It doesn't know about existing ducts, poles, permits, ground conditions or other cables.
- The place of the exchange is assumed, and so are the numbers of connectors and splices.
- The prices in `prices.csv` are made-up examples.
- Each home can only be reached from its nearest street. In real life, some of the homes marked as cut off could be served from another side.
- A cable can still cross a closed street at a corner.
- The agent test is small: 20 requests, run once.

## Licence

The code is under the MIT licence. The map data is © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under the Open Database License. That also covers the files in `data` and `example`.
