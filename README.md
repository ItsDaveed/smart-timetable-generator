# Smart Timetable Generator

A timetable generator for a single university department cohort, built
around a **backtracking (constraint satisfaction) algorithm**.

## How it works

- **Hard constraints** (never violated): no room, lecturer, or cohort
  double-booking; lab courses only in lab rooms; lecturers only scheduled
  when available; any day marked as a "free day" has zero classes.
- **Soft constraints** (used to score finished timetables): sessions
  spread evenly across the available days (no empty or overloaded days),
  gaps between classes at most 1 hour, and no more than 3 consecutive
  classes without a break.
- The algorithm tries candidate slots using a **least-loaded-day-first**
  heuristic, so it actively spreads sessions across the week rather than
  clustering them. This whole process runs multiple times with random
  tie-breaking, and the lowest-penalty (best-scoring) result is kept.

## Web app features

- Set how many courses you have (1–15) and configure each one's name,
  lecturer, type (lecture/lab), and sessions per week — right in the browser.
- Rename lecturers directly in the sidebar.
- Mark specific day(s) as completely free of classes.
- See the valid-timetable count and soft-constraint penalty score for
  whichever timetable was generated.

## Project structure

```
timetable_generator.py   # core algorithm (data, backtracking, scoring) — runnable on its own
app.py                    # Streamlit web UI wrapping the algorithm
requirements.txt          # dependencies
```

## Run it locally

```bash
# 1. Clone the repo
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>

# 2. Install dependencies
pip install -r requirements.txt

# 3a. Run the plain command-line version (uses the default 7-course dataset)
python3 timetable_generator.py

# 3b. Or run the web app (fully configurable in the browser)
python -m streamlit run app.py
```

## Live demo

[Add your Streamlit Cloud link here once deployed]
