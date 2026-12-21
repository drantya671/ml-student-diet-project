# What is on the plate?

- [Open the interactive explorer](https://drantya671.github.io/ml-student-diet-project/Profile_explorer.html)
- [Read the PDF report](https://drantya671.github.io/ml-student-diet-project/Student_diet_profiles.pdf)
- [Project documentation and Python API reference](https://drantya671.github.io/ml-student-diet-project/)

The report describes food intake, cooking conditions and purchasing priorities in a survey of 582 students. The explorer uses the saved group summaries and also works offline: open `docs/Profile_explorer.html` in a browser. Neither output needs Python to read.

## Two comparisons to try

1. Switch between **Plant-rich diets** and **Mixed diets** in the explorer. Notice the difference in emissions intensity alongside the much smaller change in PANDiet. Page 6 shows what happens to these groups when only two food clusters are allowed.
2. Select **Low produce and pulses** and compare the two purchasing groups using the Purchasing comparison below the tables. Switch the food filter to **Mixed**. The direction of the difference changes. Page 4 shows the uncertainty in both comparisons.

The filters intersect. For example, F3 and K2 together select 57 students. Each percentage in the profile breakdown uses the filtered count. The comparison column uses the full survey or the unflagged sample, depending on the checkbox. The checkbox retains the original labels. The refitting test on page 5 separately learns new clusters among the 398 unflagged students.

## Rebuild from the course data

The two original survey files are supplied separately with the assignment. Put these unchanged files together in a folder named `data`, or point the command at their existing directory.

- `Student_cluster_data_OSF_VF.xlsx` contains the student ID, food-frequency estimates, scores and emissions.
- `open_data_behavioural_determinants_VF.csv` contains the behavioural data and uses semicolons as delimiters.

The variable definitions come from the supplied `Dataset_description_file.docx`. The two data files share the same row order. Keep that order intact. No internet access is needed after installing the dependencies.

Open a terminal in the extracted folder. Tested with Python 3.12.14 and the pinned dependencies.

```sh
python -m pip install -r requirements.txt
python run.py --data "./data"
```

With the original Windows download layout, the second command can also be run in PowerShell as follows.

```powershell
python run.py --data "$HOME/Downloads/Data+Description"
```

The command regenerates the results, report and explorer and runs the numerical checks. To check the saved outputs alone, use `python verify.py`. The report text and numerical checks describe this specific cohort. Changing datasets or model settings requires revisiting the written conclusions.

## Rebuild just the reports

If you already have the saved `results/` tables, you can refresh the PDF and explorer without rerunning the clustering:

```sh
python make_report.py
python make_explorer.py
python verify.py
```

The report builders write only to `docs/`. Run `python make_docs.py` to refresh the API reference there. Open `docs/index.html` to read them offline. The live site deploys from `main` → `/docs`.

## How the project is organized

- `analyze.py` checks source alignment, constructs features and implements k-means++, Lloyd updates, Euclidean silhouette, Calinski-Harabasz and pair-count adjusted Rand index using NumPy. Each candidate uses seed 41 and 20 starts. Groups are ordered by their mean vegetable intake, cooking skills or ethical concern within the corresponding view.
- `extensions.py` compares emissions with 5,000 within-group bootstrap replicates per contrast (seed 413), refits the three-group food model seven times with one feature omitted, compares two and three food groups and calculates all 72 explorer selections.
- `make_report.py` draws the report using ReportLab. `make_explorer.py` uses pandas to render the tables and Python’s XML library to generate SVG figures for all 72 aggregate states. A small JavaScript handler changes the displayed state; the report works offline. The template is a source file. Open `docs/Profile_explorer.html` to use the finished explorer.
- `verify.py` tests the algorithms on a small example and cross-checks model choices, tables, group sizes, survey results and explorer counts.

## Results directory

| File | What it contains |
| --- | --- |
| assignments.csv | Workbook IDs, reporting flag and three assignments per student |
| profiles.csv | Group sizes and means in original units. Blank cells indicate measures outside that view's profile table. |
| distributions.csv and data_audit.json | Descriptive statistics, zeros, missingness, age cutoffs, score differences and alignment checks |
| models.csv and stability.csv | All candidate solutions, median baselines, repeated seeds, subsamples and the unflagged refit |
| counts_*.csv and overlap.csv | Three cross-tabulations and corresponding adjusted Rand indices |
| emissions_contrasts.csv | First minus second group means in kg CO2e per 2,000 kcal. Within each food group, the order is P2 minus P1. The interval holds labels fixed. |
| food_two_vs_three.csv | Three food groups on rows and two alternative food groups on columns |
| food_boundaries.csv | Silhouette by food group, negative counts and quartiles of emissions intensity |
| feature_sensitivity.csv | Agreement with the full food model after dropping each input |
| explorer_groups.csv | Aggregate counts and means across the filter combinations. A zero in a profile filter means all groups in that view. |

F1 denotes low produce and pulses, F2 a mixed diet with meat and fish, and F3 a plant-rich diet low in the selected meats. K1 and K2 indicate lower and higher cooking scores. P1 and P2 indicate lower and higher reported organic and local food consumption alongside different food-choice priorities. These labels describe group averages. The questionnaire does not measure purchase transactions or isolate causal effects.
