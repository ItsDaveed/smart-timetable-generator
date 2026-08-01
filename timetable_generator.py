"""
Smart Timetable Generator - Backtracking Algorithm
Scope: Single department (Computer Science), single cohort, one semester.

HARD CONSTRAINTS (must never be violated):
  1. A room cannot host two classes at the same time slot.
  2. A lecturer cannot teach two classes at the same time slot.
  3. The cohort can only attend one class at a time (since there is one
     cohort, this also happens to make constraints 1 and 2 redundant in
     THIS specific dataset -- but they are kept explicit so the code
     still works correctly if more cohorts/rooms are added later).
  4. A course can only be placed in a room whose type matches the
     course type (lecture -> lecture room, lab -> lab room).
  5. A lecturer cannot be scheduled during their declared unavailable slots.
  6. Any day passed in as a "free day" (blocked_days) has zero sessions
     placed on it.

SOFT CONSTRAINTS (used only to SCORE finished timetables, not to reject them):
  1. Gaps between the cohort's classes on the same day should be at most
     1 hour (i.e. at most 1 free period between two classes).
  2. No more than 3 consecutive classes in a row without a break.
  3. Sessions should be spread across the week -- no day should be left
     completely empty while another day is overloaded.

APPROACH:
  At each placement decision, backtracking tries candidate (day, period,
  room) slots using a LEAST-LOADED-DAY-FIRST heuristic: days with fewer
  sessions already assigned so far are tried before days with more, so
  the search actively spreads sessions across the week rather than
  clustering them into whichever days it reaches first. Any day marked
  as a "free day" is excluded from the candidate list entirely (a hard
  constraint, not just a preference).

  This whole process is repeated NUM_TRIALS times, with random tie-
  breaking between equally-loaded days each time, and every resulting
  timetable is scored with the soft constraints. The lowest-penalty
  (best) one is kept.
"""

from collections import defaultdict
import copy
import random

# ---------------------------------------------------------------------------
# 1. DATASET
# ---------------------------------------------------------------------------

DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
PERIODS = [1, 2, 3, 4, 5]  # P1 = 9-10am, P2 = 10-11am, ... P5 = 1-2pm

ROOMS = {
    'R1': {'name': 'Lecture Hall A', 'type': 'lecture', 'capacity': 80},
    'R2': {'name': 'Lab 1',          'type': 'lab',     'capacity': 30},
    'R3': {'name': 'Classroom B',    'type': 'lecture', 'capacity': 40},
}

LECTURERS = {
    'L1': {'name': 'Lecturer A', 'unavailable': [('Fri', p) for p in PERIODS]},
    'L2': {'name': 'Lecturer B', 'unavailable': [('Mon', 1)]},
    'L3': {'name': 'Lecturer C', 'unavailable': []},
    'L4': {'name': 'Lecturer D', 'unavailable': [('Wed', 4), ('Wed', 5)]},
}

COURSES = {
    'C1': {'name': 'Course 1', 'lecturer': 'L1', 'type': 'lecture', 'sessions': 2},
    'C2': {'name': 'Course 2', 'lecturer': 'L2', 'type': 'lecture', 'sessions': 2},
    'C3': {'name': 'Course 3', 'lecturer': 'L3', 'type': 'lab',     'sessions': 1},
    'C4': {'name': 'Course 4', 'lecturer': 'L4', 'type': 'lecture', 'sessions': 2},
    'C5': {'name': 'Course 5', 'lecturer': 'L1', 'type': 'lecture', 'sessions': 2},
    'C6': {'name': 'Course 6', 'lecturer': 'L2', 'type': 'lab',     'sessions': 1},
    'C7': {'name': 'Course 7', 'lecturer': 'L3', 'type': 'lecture', 'sessions': 2},
}

NUM_TRIALS = 200   # number of randomized backtracking attempts to run
RANDOM_SEED = 42    # fixed seed so the "best" result is reproducible on every run


# ---------------------------------------------------------------------------
# 2. BUILD THE LIST OF SESSIONS TO SCHEDULE
# ---------------------------------------------------------------------------

def build_sessions():
    """Expand each course into individual weekly sessions.
    e.g. Course 1 with 2 sessions/week -> C1-S1, C1-S2
    """
    sessions = []
    for cid, c in COURSES.items():
        for i in range(1, c['sessions'] + 1):
            sessions.append({
                'id': f"{cid}-S{i}",
                'course_id': cid,
                'course_name': c['name'],
                'lecturer': c['lecturer'],
                'type': c['type'],
            })

    # Heuristic (not required, but speeds up search and is worth mentioning
    # in a report): schedule the most-constrained lecturers first, since
    # they have fewer valid slots and are more likely to cause backtracking.
    sessions.sort(key=lambda s: -len(LECTURERS[s['lecturer']]['unavailable']))
    return sessions


# ---------------------------------------------------------------------------
# 3. HARD CONSTRAINT CHECK
# ---------------------------------------------------------------------------

def is_valid(assignment, day, period, room_id, lecturer_id):
    for a in assignment.values():
        if a['day'] == day and a['period'] == period:
            if a['room'] == room_id:
                return False        # room double-booked
            if a['lecturer'] == lecturer_id:
                return False        # lecturer double-booked
            return False             # cohort can only attend one class at a time
    return True


# ---------------------------------------------------------------------------
# 4. BACKTRACKING SEARCH
# ---------------------------------------------------------------------------

def backtrack_one(sessions, index, assignment, room_order, blocked_days=frozenset()):
    """Find ONE complete valid timetable. At each session, candidate
    (day, period, room) slots are tried with a LEAST-LOADED-DAY-FIRST
    heuristic: days with fewer sessions already assigned so far are tried
    before days with more, so the search actively spreads sessions across
    the week instead of just filling in whatever slot it finds first.
    Ties (days with equal load) are broken randomly for variety.

    blocked_days: a set of day names (e.g. {"Fri"}) that must never have
    any session placed on them -- this is a HARD constraint, enforced by
    simply never generating them as candidates in the first place."""
    if index == len(sessions):
        return True

    session = sessions[index]
    lecturer = session['lecturer']
    unavailable = LECTURERS[lecturer]['unavailable']

    day_counts = defaultdict(int)
    for a in assignment.values():
        day_counts[a['day']] += 1

    candidates = []
    for day in DAYS:
        if day in blocked_days:
            continue
        for period in PERIODS:
            if (day, period) in unavailable:
                continue
            for room_id in room_order:
                room = ROOMS[room_id]
                if room['type'] != session['type']:
                    continue
                candidates.append((day, period, room_id))

    random.shuffle(candidates)  # randomize within same day-load tier
    candidates.sort(key=lambda c: day_counts[c[0]])  # least-loaded day first

    for day, period, room_id in candidates:
        if is_valid(assignment, day, period, room_id, lecturer):
            assignment[session['id']] = {
                'day': day, 'period': period, 'room': room_id,
                'lecturer': lecturer, 'course_id': session['course_id'],
                'course_name': session['course_name'],
            }
            if backtrack_one(sessions, index + 1, assignment, room_order, blocked_days):
                return True
            del assignment[session['id']]
    return False


def search_many(sessions, num_trials, blocked_days=frozenset()):
    """Run the load-balancing backtracking num_trials times (each with a
    different random tie-break order) and return every valid timetable
    found, so the caller can pick the lowest-penalty one."""
    solutions = []
    room_ids = list(ROOMS.keys())

    for _ in range(num_trials):
        room_order = room_ids[:]
        random.shuffle(room_order)

        assignment = {}
        found = backtrack_one(sessions, 0, assignment, room_order, blocked_days)
        if found:
            solutions.append(copy.deepcopy(assignment))

    return solutions


# ---------------------------------------------------------------------------
# 5. SOFT CONSTRAINT SCORING (lower = better, 0 = perfect)
# ---------------------------------------------------------------------------

def score_solution(assignment, blocked_days=frozenset()):
    day_periods = defaultdict(list)
    for a in assignment.values():
        day_periods[a['day']].append(a['period'])

    penalty = 0

    # Soft constraint 3: spread sessions across the AVAILABLE week (i.e.
    # excluding any days deliberately kept free) instead of leaving one of
    # those available days empty / dumping everything into one or two days.
    available_days = [d for d in DAYS if d not in blocked_days]
    total_sessions = sum(len(p) for p in day_periods.values())
    if available_days:
        target_per_day = total_sessions / len(available_days)
        for day in available_days:
            count = len(day_periods.get(day, []))
            if count == 0:
                penalty += 3  # strongly discourage a totally empty day
            elif count > target_per_day + 1:
                penalty += (count - target_per_day - 1)

    for periods in day_periods.values():
        periods = sorted(periods)

        # Soft constraint 1: gaps should be at most 1 hour (1 free period)
        for i in range(len(periods) - 1):
            gap = periods[i + 1] - periods[i] - 1
            if gap > 1:
                penalty += (gap - 1)

        # Soft constraint 2: no more than 3 consecutive classes
        run = 1
        for i in range(1, len(periods)):
            if periods[i] == periods[i - 1] + 1:
                run += 1
                if run > 3:
                    penalty += 1
            else:
                run = 1

    return penalty


# ---------------------------------------------------------------------------
# 6. OUTPUT
# ---------------------------------------------------------------------------

def print_timetable(assignment):
    grid = {(a['day'], a['period']): a for a in assignment.values()}
    col_width = 20

    header = "Period".ljust(8) + "".join(day.ljust(col_width) for day in DAYS)
    print(header)
    print("-" * len(header))

    for period in PERIODS:
        row = f"P{period}".ljust(8)
        for day in DAYS:
            cell = grid.get((day, period))
            if cell:
                text = f"{cell['course_name']} ({cell['room']})"
            else:
                text = "-"
            row += text.ljust(col_width)
        print(row)


def main():
    random.seed(RANDOM_SEED)  # remove this line if you want a different result each run

    sessions = build_sessions()
    solutions = search_many(sessions, NUM_TRIALS)

    print(f"Sessions to schedule  : {len(sessions)}")
    print(f"Valid timetables found: {len(solutions)} (out of {NUM_TRIALS} randomized attempts)")

    if not solutions:
        print("No valid timetable could be generated with the current constraints.")
        return

    best = min(solutions, key=score_solution)
    best_score = score_solution(best)
    print(f"Best soft-constraint penalty score: {best_score} (0 = no soft violations)\n")

    print_timetable(best)


if __name__ == "__main__":
    main()
