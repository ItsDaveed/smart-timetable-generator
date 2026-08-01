"""
Streamlit web demo for the Smart Timetable Generator.
Wraps the backtracking algorithm in timetable_generator.py with a browser
UI so it can be shared as a live link (no local Python needed to view it).

Features:
  - Configurable number of courses (not fixed at 7) -- each with its own
    name, lecturer, type (lecture/lab), and sessions/week, editable
    directly in the browser.
  - Optional "free day(s)" -- days that must have zero classes. This is
    enforced as a HARD constraint in the algorithm itself (see
    timetable_generator.backtrack_one's blocked_days parameter), not just
    a display filter.
"""

import streamlit as st
import pandas as pd

from timetable_generator import (
    build_sessions, search_many, score_solution,
    DAYS, PERIODS, NUM_TRIALS, RANDOM_SEED, random,
    COURSES, LECTURERS,
)

st.set_page_config(page_title="CS Department Timetable Generator", layout="wide")

st.title("Smart Timetable Generator")
st.caption("Backtracking algorithm (CSP) with hard constraints + soft-constraint scoring")

LECTURER_IDS = list(LECTURERS.keys())

# ---------------------------------------------------------------------------
# SIDEBAR: lecturer names, course count, free days, search settings
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Lecturers")
    with st.expander("Edit lecturer names", expanded=False):
        for lid in LECTURER_IDS:
            LECTURERS[lid]["name"] = st.text_input(
                lid, value=LECTURERS[lid]["name"], key=f"lecturer_name_{lid}"
            )

    st.divider()
    st.header("Courses")
    num_courses = st.number_input(
        "How many courses?", min_value=1, max_value=15,
        value=7, step=1, key="num_courses",
    )

    st.divider()
    st.header("Free Day(s)")
    blocked_days = st.multiselect(
        "Days to keep completely free of classes",
        options=DAYS,
        default=[],
        help="Selected days will have zero classes scheduled — enforced "
             "as a hard rule, not just a preference.",
    )

    show_lecturer = st.checkbox("Show lecturer name in grid", value=False)

    st.divider()
    st.header("Search Settings")
    trials = st.slider("Randomized search attempts", 50, 1000, NUM_TRIALS, step=50)
    seed = st.number_input("Random seed", value=RANDOM_SEED, step=1)

# ---------------------------------------------------------------------------
# MAIN AREA: per-course configuration (name, lecturer, type, sessions/week)
# ---------------------------------------------------------------------------
st.subheader("Configure Your Courses")

course_configs = []
with st.expander(f"Edit all {num_courses} course(s)", expanded=True):
    header = st.columns([3, 2, 2, 2])
    header[0].markdown("**Course name**")
    header[1].markdown("**Lecturer**")
    header[2].markdown("**Type**")
    header[3].markdown("**Sessions/week**")

    for i in range(1, num_courses + 1):
        cid = f"C{i}"
        default_lecturer = LECTURER_IDS[(i - 1) % len(LECTURER_IDS)]
        default_type = "lab" if i % 3 == 0 else "lecture"
        default_sessions = 1 if default_type == "lab" else 2

        cols = st.columns([3, 2, 2, 2])
        name = cols[0].text_input(
            "name", value=f"Course {i}", key=f"course_{i}_name", label_visibility="collapsed"
        )
        lecturer = cols[1].selectbox(
            "lecturer", options=LECTURER_IDS,
            index=LECTURER_IDS.index(default_lecturer),
            format_func=lambda lid: LECTURERS[lid]["name"],
            key=f"course_{i}_lecturer", label_visibility="collapsed",
        )
        ctype = cols[2].selectbox(
            "type", options=["lecture", "lab"],
            index=0 if default_type == "lecture" else 1,
            key=f"course_{i}_type", label_visibility="collapsed",
        )
        sessions_per_week = cols[3].number_input(
            "sessions", min_value=1, max_value=4, value=default_sessions,
            key=f"course_{i}_sessions", label_visibility="collapsed",
        )
        course_configs.append({
            "id": cid, "name": name, "lecturer": lecturer,
            "type": ctype, "sessions": int(sessions_per_week),
        })

generate = st.button("Generate Timetable", type="primary")

# ---------------------------------------------------------------------------
# GENERATE
# ---------------------------------------------------------------------------
if generate:
    # Rebuild COURSES fresh from the current UI state (handles course
    # count shrinking/growing between runs cleanly).
    COURSES.clear()
    for c in course_configs:
        COURSES[c["id"]] = {
            "name": c["name"], "lecturer": c["lecturer"],
            "type": c["type"], "sessions": c["sessions"],
        }

    blocked_set = set(blocked_days)
    total_sessions = sum(c["sessions"] for c in course_configs)
    available_slots = (len(DAYS) - len(blocked_set)) * len(PERIODS)

    if total_sessions > available_slots:
        st.error(
            f"Not enough room: you have {total_sessions} sessions to schedule, but only "
            f"{available_slots} slots available ({len(DAYS) - len(blocked_set)} open days × "
            f"{len(PERIODS)} periods) after blocking {len(blocked_set)} day(s). "
            f"Reduce the number of free days, or reduce total sessions."
        )
    else:
        random.seed(int(seed))
        sessions = build_sessions()

        with st.spinner(f"Running backtracking search ({trials} attempts)..."):
            solutions = search_many(sessions, trials, blocked_days=blocked_set)

        if not solutions:
            st.error(
                "No valid timetable could be generated with the current setup. "
                "This usually means a lecturer's availability conflicts with your "
                "chosen free day(s). Try freeing up a different day, or fewer days."
            )
        else:
            best = min(solutions, key=lambda s: score_solution(s, blocked_days=blocked_set))
            best_score = score_solution(best, blocked_days=blocked_set)

            col1, col2 = st.columns(2)
            col1.metric("Valid timetables found", f"{len(solutions)} / {trials}")
            col2.metric(
                "Soft-constraint penalty",
                best_score,
                help="0 = no soft-constraint violations (empty/overloaded "
                     "available days, gaps > 1hr, or > 3 consecutive classes)",
            )

            if blocked_set:
                st.caption(f"Free day(s) enforced: {', '.join(sorted(blocked_set, key=DAYS.index))}")

            grid = {(a["day"], a["period"]): a for a in best.values()}
            table = []
            for period in PERIODS:
                row = {"Period": f"P{period}"}
                for day in DAYS:
                    cell = grid.get((day, period))
                    if not cell:
                        row[day] = ""
                    elif show_lecturer:
                        lecturer_name = LECTURERS[cell["lecturer"]]["name"]
                        row[day] = f"{cell['course_name']} ({cell['room']}) — {lecturer_name}"
                    else:
                        row[day] = f"{cell['course_name']} ({cell['room']})"
                table.append(row)

            df = pd.DataFrame(table).set_index("Period")
            st.dataframe(df, use_container_width=True)

            with st.expander("About the algorithm"):
                st.markdown(
                    """
                    - **Hard constraints** (never violated): no room/lecturer/cohort
                      clashes, correct room type, lecturer availability, and any
                      day you've marked as free stays completely free.
                    - **Soft constraints** (used to *score* finished timetables):
                      sessions spread evenly across the available days (no empty
                      or overloaded days), gaps at most 1 hour, and no more than
                      3 consecutive classes without a break.
                    - The algorithm runs backtracking multiple times, using a
                      least-loaded-day-first heuristic at each placement, then
                      keeps the lowest-penalty timetable found.
                    """
                )
else:
    st.info("Configure your courses above, then click **Generate Timetable**.")
