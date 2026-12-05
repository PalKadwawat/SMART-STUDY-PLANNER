# Smart Study Planner for College Students (Tkinter version)

Bennett University · Computational Thinking and Programming (2026CSAE100)

This version uses only Python. It has no HTML, CSS or JavaScript, and nothing needs to be installed. It uses the libraries named in the report: **tkinter** (with ttk and colorchooser), **csv** and **datetime**, plus **hashlib** for passwords.

## 1. How to run

1. Make a folder, for example `SmartStudyPlanner`. Put `smart_study_planner.py` and `test_cases.py` in it.
2. In VS Code, use **File → Open Folder** to open that folder, then **Terminal → New Terminal**.
3. Start the app:
   ```
   python smart_study_planner.py
   ```
   A window opens. Click **Create Account**, register, then sign in.
4. Run the 5 report tests:
   ```
   python test_cases.py
   ```
5. On Mac/Linux, type `python3` instead of `python`.

**If you see `ModuleNotFoundError: No module named 'tkinter'`:**
- **Windows:** run the Python installer again, choose **Modify**, and tick **"tcl/tk and IDLE"**.
- **Linux:** run `sudo apt install python3-tk`.
- **Mac:** use the Python installer from python.org.

The CSV files `users.csv`, `tasks.csv`, `settings.csv` and `exams.csv` are created automatically, next to the program, on the first run.

## 2. Why one file?

Everything is in one file, `smart_study_planner.py`, so nothing can go missing and no import can break. The file is divided into 7 clearly marked sections, which match the modules in the report:

| Section | What it does |
|---|---|
| 1 Imports and settings | libraries, CSV column names, formula weights, burnout limit |
| 2 CSV file handling | read / write `users.csv`, `tasks.csv`, `settings.csv`, `exams.csv` |
| 3 User Profile & Auth | register, Gmail check, SHA-256 password hash, sign in, activity streak |
| 4 Smart Priority Scheduler | priority score, sorting, study plan, burnout check, exam readiness, input checks |
| 5 Theme and design helpers | light/dark colours, colour mixing, gradient banners, hover buttons, choice pills, cards, progress bars, tables, sidebar menu |
| 6 Screens | Sign In, Register, Dashboard, Add/Edit Task, View Tasks, Mark Complete, Generate Plan, Exam Readiness, Settings, Profile |
| 7 Scrolling and start | touchpad / mouse-wheel / Page Up-Down scrolling, then creates the window |

`test_cases.py` is a separate file because it is the testing part of the report.

## 3. How it works (simple words)

**Look and feel**
- After sign in, a dark **sidebar menu** on the left shows every option. The page you are on is highlighted.
- Every page starts with a **gradient banner**, drawn on a Canvas as 80 thin coloured stripes (`draw_gradient`). The colours come from mixing your accent colour with black and white (`mix_colours`).
- **Buttons** are Labels that react to clicks and darken when the mouse is over them (`make_clickable`). This way they look the same on Windows, Mac and Linux.
- Tasks are coloured by priority: **High** (score 7+) red, **Medium** (5 to 7) orange, **Low** green.
- **Progress bars** show exam readiness and today's study load compared with the 8-hour limit.
- **Settings apply instantly:** click Light/Dark, a font size, or a colour swatch, and the whole app redraws in the new look.
- If you pick a very light accent colour, button text automatically turns dark so it stays readable (`readable_text`).

**Scrolling**
The whole page scrolls with a two-finger touchpad swipe, the mouse wheel, or the Page Up / Page Down keys. Small touchpad movements are added up in `scroll_buffer`, so scrolling is smooth and not jumpy. Tables are made tall enough to show every row, so you never get stuck inside a table.

**Logic**

- **Screens:** each screen is a function such as `show_dashboard()`. It first calls `start_screen()`, which removes the old widgets and draws the coloured title bar. Then it adds labels, text boxes, tables and buttons.
- **Buttons:** each button calls a normal function, for example `command=save_task_form`. That function reads the text boxes from the `widgets` dictionary, checks the input, saves to CSV and shows a message box.
- **Priority score:** `calculate_priority(W, T, D)` = `(W × 0.4) + ((10 − min(T, 10)) × 0.4) + (D × 0.2)`. The formula has no division, so dividing by zero is impossible. A deadline of today gives T = 0, which is the maximum urgency (4.0).
- **Sorting:** `get_sorted_pending()` scores every pending task and sorts the list with `sort(key=get_score, reverse=True)`.
- **Plan (pseudocode steps 7–9):** `generate_plan()` uses a `while` loop to give time to the sorted tasks until the available hours run out. A task that only partly fits is "Partly planned", and the rest of it is listed under "Remaining tasks".
- **Burnout:** `is_overloaded(hours)` returns True when hours > 8. The plan screen then shows a red box **and** a warning pop-up (modal). The dashboard also warns if more than 8 hours of tasks are due on the same date.
- **Exam readiness:** `Readiness = C + (100 − C) × (min(days left, 30) / 30) × 0.5`, where C is the % of syllabus done. An alert appears if readiness is below 60 and the exam is within 7 days.
- **Streak:** if you are active on the day after your last activity (sign in or complete a task), the streak goes up by 1. If you miss a day, it restarts at 1.
- **Settings:** theme and font size are chosen with pill buttons. The accent colour comes from 6 swatches or Tkinter's `colorchooser`. Everything is saved in `settings.csv` and applied immediately.
- **Input errors:** every number and date is converted inside `try/except ValueError`. Wrong input shows a friendly pop-up instead of crashing.
- **Deadline box:** you can type a date such as `2026-12-05`, or just the number of days from today, such as `2` (`0` = today). This matches "Deadline = 2 days" in the report.

## 4. Ten likely viva questions

1. **How is the priority score calculated?** `S = (W×0.4) + ((10 − min(T,10))×0.4) + (D×0.2)`. For Math (W 8, T 2, D 3): 3.2 + 3.2 + 0.6 = **7.0**.
2. **How do you stop a division by zero?** The priority formula has no division at all. The readiness formula divides only by the fixed number 30. A deadline of today simply gives T = 0.
3. **Why `min(T, 10)`?** So a deadline 10 or more days away gets 0 urgency, and that part of the score never becomes negative.
4. **Why Tkinter?** It comes built into Python, so nothing needs to be installed, and it gives windows, buttons, tables (`ttk.Treeview`) and a colour chooser.
5. **Why CSV instead of a database?** It is built in, simple, and you can open it in Excel to check the data. A large app would use a database such as SQLite.
6. **How are passwords kept safe?** Only the SHA-256 hash is saved. At sign in, we hash the typed password and compare the two hashes.
7. **How do you handle wrong input like "abc" for hours?** `float("abc")` raises a `ValueError`. `try/except` catches it and shows an error pop-up.
8. **When does the burnout warning appear?** When the hours planned for one day are more than 8 (`is_overloaded`). For example, 9.5 hours triggers it.
9. **How is the data saved?** After every change (add, edit, delete, complete, settings), the whole CSV file is rewritten with `csv.DictWriter`.
10. **How does the streak work?** We save the date you were last active. Being active the next day adds 1. Missing a day restarts the streak at 1.

## 5. What was simplified, and how to change the weights

- The student types in the syllabus % for each exam; it is not calculated from tasks.
- Exam dates are saved in a fourth file, `exams.csv`. The report lists only three CSV files, so you may want to add it there.
- Deadlines are typed as a date or a number of days. Tkinter has no built-in calendar picker.
- Error pop-ups show one problem at a time.

**To change the weights**, edit these lines at the top of `smart_study_planner.py`:
```python
WEIGHT_FACTOR = 0.4
URGENCY_FACTOR = 0.4
HOURS_FACTOR = 0.2
MAX_DAYS = 10
BURNOUT_LIMIT = 8
```
Keep the three factors adding up to 1.0. The formula shown on screen updates by itself. If you change them, also update the expected 7.0 in Test 2 of `test_cases.py`.
