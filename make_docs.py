"""Generate the project's static overview and pydoc function reference."""
import importlib
import inspect
from html import escape
from pathlib import Path
import pydoc
import shutil

ROOT = Path(__file__).resolve().parent
REPO = "https://github.com/drantya671/ml-student-diet-project"
MODULES = {
    "run": "Pipeline and command line",
    "analyze": "Survey preparation and clustering",
    "extensions": "Uncertainty and sensitivity checks",
    "make_report": "PDF generation",
    "make_explorer": "Offline explorer generation",
    "verify": "Numerical and output checks",
    "make_docs": "Documentation generation",
}

OVERVIEW = """<h1>Student diet project documentation</h1>
<p>Machine Learning · Project 2 · Lodz University of Technology</p>
<p>The study uses three separate k-means models to describe food intake, cooking
conditions and purchasing habits in a survey of 582 students. It is an exploratory
study, not a prediction or causal analysis.</p>

<h2>How the project runs</h2>
<ol>
  <li><a href="analyze.html">analyze.py</a> checks alignment between the two course
      files, builds the features, fits the three views, and writes profiles and diagnostics.</li>
  <li><a href="extensions.html">extensions.py</a> compares estimated emissions,
      checks sensitivity to model choices, and builds the 72 aggregate explorer states.</li>
  <li><a href="make_report.html">make_report.py</a> reads the saved results to build the PDF.
      <a href="make_explorer.html">make_explorer.py</a> reads the aggregate table to build the interactive page.</li>
  <li><a href="verify.html">verify.py</a> checks the clustering routines on a toy problem
      and checks that the saved outputs agree with the reported results.</li>
</ol>
<p><a href="run.html">run.py</a> runs these steps in order. The explorer filters
precomputed results; opening it does not rerun clustering or read individual responses.</p>

<h2>Rebuild locally</h2>
<p>From the repository root, install the pinned dependencies. For a full rebuild,
place the original XLSX and semicolon-delimited CSV from the assignment in
<code>data/</code>, preserving their original row order.</p>
<pre><code>python -m pip install -r requirements.txt
python run.py --data ./data</code></pre>
<p>To refresh the reports from the saved <code>results/</code> tables, or rebuild
these documentation pages without reading the raw survey data:</p>
<pre><code>python make_report.py
python make_explorer.py
python verify.py
python make_docs.py</code></pre>

<h2>Where to look</h2>
<table><thead><tr><th scope="col">File or folder</th><th scope="col">Contents</th></tr></thead><tbody>
<tr><th scope="row"><code>results/profiles.csv</code></th><td>Group sizes and profile means in original units</td></tr>
<tr><th scope="row"><code>results/models.csv</code> and <code>stability.csv</code></th><td>Candidate fits, baselines and refitting checks</td></tr>
<tr><th scope="row"><code>results/emissions_contrasts.csv</code></th><td>Differences in group means and fixed-label bootstrap intervals</td></tr>
<tr><th scope="row"><code>results/explorer_groups.csv</code></th><td>Aggregate values for each filter combination</td></tr>
<tr><th scope="row"><code>explorer_template.html.txt</code></th><td>Editable source for the explorer layout and controls</td></tr>
</tbody></table>
<p>Use the sidebar links for function signatures and docstrings. See the PDF
for the statistical interpretation and limitations.</p>"""


def wrap(title, body, active):
    """Add the shared navigation and stylesheet to one document."""
    links = {"index": "Overview", **{name: f"{name}.py" for name in MODULES}}
    current = ' aria-current="page"'
    nav = "".join(
        f'<li><a{current if name == active else ""} '
        f'href="{name}.html">{escape(label)}</a></li>'
        for name, label in links.items()
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Student diet project</title>
<link rel="stylesheet" href="docs.css">
</head>
<body>
<header><a class="brand" href="index.html">Student diet project</a>
<nav aria-label="Project links"><a href="Profile_explorer.html">Explorer</a>
<a href="Student_diet_profiles.pdf">PDF report</a>
<a href="{REPO}">GitHub repository</a></nav></header>
<div class="layout"><aside><nav aria-label="Documentation"><ul>{nav}</ul></nav></aside>
<main>{body}<footer>Function reference generated with Python's <code>pydoc</code>.</footer></main></div>
</body></html>
"""


def module_page(name):
    """Read one module's public functions and format them with pydoc."""
    module = importlib.import_module(name)
    renderer = pydoc.HTMLDoc()
    synopsis = renderer.markup(inspect.getdoc(module) or "", renderer.preformat).replace("&nbsp;", " ")
    functions = [
        (label, func) for label, func in inspect.getmembers(module, inspect.isfunction)
        if not label.startswith("_") and func.__module__ == name
    ]
    reference = "".join(renderer.docroutine(func, label, name).replace("&nbsp;", " ") for label, func in functions)
    return (
        f'<h1><code>{escape(name)}.py</code></h1><p>{escape(MODULES[name])}</p>'
        f'<div class="synopsis">{synopsis}</div>'
        f'<p><a href="{REPO}/blob/main/{name}.py">View source on GitHub</a></p>'
        f'<h2>Functions</h2>{reference}'
    )


def main():
    """Build the self-contained Pages directory from the reference and reports."""
    out = ROOT / "docs"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(wrap("Documentation", OVERVIEW, "index"), encoding="utf-8")
    for name in MODULES:
        (out / f"{name}.html").write_text(wrap(name, module_page(name), name), encoding="utf-8")
    # The published explorer is inside docs/, so its back link is a sibling.
    explorer = (ROOT / "Profile_explorer.html").read_text(encoding="utf-8")
    old_href = 'href="./docs/index.html"'
    if explorer.count(old_href) != 1:
        raise ValueError("Expected one documentation link in the generated explorer.")
    (out / "Profile_explorer.html").write_text(
        explorer.replace(old_href, 'href="./index.html"'), encoding="utf-8")
    shutil.copyfile(ROOT / "Student_diet_profiles.pdf", out / "Student_diet_profiles.pdf")
    print(f"Prepared {len(MODULES) + 1} documentation pages and both reports in docs/")


if __name__ == "__main__":
    main()
