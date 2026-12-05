# =====================================================================
#  SMART STUDY PLANNER FOR COLLEGE STUDENTS
#  Bennett University - Computational Thinking and Programming (2026CSAE100)
#
#  A desktop app made ONLY with Python (Tkinter GUI + CSV files).
#  Run it with:   python smart_study_planner.py
#
#  The file is divided into 7 sections:
#    SECTION 1 - Imports and settings
#    SECTION 2 - CSV file handling     (users.csv, tasks.csv, settings.csv, exams.csv)
#    SECTION 3 - User Profile & Auth   (register, sign in, activity streak)
#    SECTION 4 - Smart Priority Scheduler (score, sort, plan, burnout, readiness)
#    SECTION 5 - Theme helpers          (colours, fonts, ready-made widgets)
#    SECTION 6 - Screens of the app     (login, dashboard, tasks, plan, ...)
#    SECTION 7 - Start the program
# =====================================================================


# =====================================================================
# SECTION 1 - IMPORTS AND SETTINGS
# =====================================================================

import csv
import os
import sys
import hashlib
from datetime import date, datetime, timedelta

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import colorchooser
from tkinter import font as tkfont

# The CSV files are saved in the same folder as this Python file.
DATA_FOLDER = os.path.dirname(os.path.abspath(__file__))

# Column names (header row) of every CSV file.
USER_FIELDS = ["name", "email", "phone", "year", "password_hash", "streak", "last_active"]
TASK_FIELDS = ["id", "email", "subject", "weight", "deadline", "hours", "status"]
SETTINGS_FIELDS = ["email", "theme", "font_size", "accent"]
EXAM_FIELDS = ["id", "email", "subject", "exam_date", "completion"]

# Numbers used in the priority formula:
#   S_i = (W_i * 0.4) + ((10 - min(T_i, 10)) * 0.4) + (D_i * 0.2)
# To change the formula, change ONLY these numbers.
WEIGHT_FACTOR = 0.4      # topic weightage / difficulty
URGENCY_FACTOR = 0.4     # how close the deadline is
HOURS_FACTOR = 0.2       # how long the task is
MAX_DAYS = 10            # 10 or more days away = no urgency

# More than this many study hours in one day = burnout warning.
BURNOUT_LIMIT = 8

# Default look of the app (used until the user saves their own settings).
DEFAULT_SETTINGS = {"email": "", "theme": "light", "font_size": "medium", "accent": "#6c5ce7"}


# =====================================================================
# SECTION 2 - CSV FILE HANDLING
# Only this section opens CSV files. Everything else calls these functions.
# =====================================================================

# Build the full path of a CSV file, for example ".../tasks.csv".
def get_path(file_name):
    return os.path.join(DATA_FOLDER, file_name)


# Write a list of rows (dictionaries) into a CSV file (the whole file is rewritten).
def write_rows(file_name, fields, rows):
    with open(get_path(file_name), "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


# Read all rows of a CSV file as a list of dictionaries.
# If the file does not exist yet, it is created with only the header row.
def read_rows(file_name, fields):
    if not os.path.exists(get_path(file_name)):
        write_rows(file_name, fields, [])
    rows = []
    try:
        with open(get_path(file_name), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                rows.append(row)
    except OSError:
        # If the file cannot be opened, carry on with an empty list.
        rows = []
    return rows


# Create all CSV files on the first run.
def setup_files():
    read_rows("users.csv", USER_FIELDS)
    read_rows("tasks.csv", TASK_FIELDS)
    read_rows("settings.csv", SETTINGS_FIELDS)
    read_rows("exams.csv", EXAM_FIELDS)


# Load / save all users.
def load_users():
    return read_rows("users.csv", USER_FIELDS)


def save_users(users):
    write_rows("users.csv", USER_FIELDS, users)


# Find one user by Gmail. Returns the user dictionary, or None if not found.
def find_user(email):
    for user in load_users():
        if user["email"] == email:
            return user
    return None


# Load / save all tasks (of every user).
def load_tasks():
    return read_rows("tasks.csv", TASK_FIELDS)


def save_tasks(tasks):
    write_rows("tasks.csv", TASK_FIELDS, tasks)


# Return only the tasks of one user.
def load_tasks_for(email):
    result = []
    for task in load_tasks():
        if task["email"] == email:
            result.append(task)
    return result


# Load / save all exams (of every user).
def load_exams():
    return read_rows("exams.csv", EXAM_FIELDS)


def save_exams(exams):
    write_rows("exams.csv", EXAM_FIELDS, exams)


# Return only the exams of one user.
def load_exams_for(email):
    result = []
    for exam in load_exams():
        if exam["email"] == email:
            result.append(exam)
    return result


# Check that a colour looks like "#1a2b3c".
def is_valid_colour(text):
    if len(text) != 7 or text[0] != "#":
        return False
    for letter in text[1:].lower():
        if letter not in "0123456789abcdef":
            return False
    return True


# Return the saved settings of one user, or the default settings.
# Any damaged value in the file is replaced by the default value.
def get_user_settings(email):
    settings = dict(DEFAULT_SETTINGS)
    settings["email"] = email
    for row in read_rows("settings.csv", SETTINGS_FIELDS):
        if row["email"] == email:
            if row["theme"] in ["light", "dark"]:
                settings["theme"] = row["theme"]
            if row["font_size"] in ["small", "medium", "large"]:
                settings["font_size"] = row["font_size"]
            if is_valid_colour(row["accent"]):
                settings["accent"] = row["accent"]
    return settings


# Save (add or replace) the settings of one user.
def save_user_settings(email, theme, font_size, accent):
    all_rows = read_rows("settings.csv", SETTINGS_FIELDS)
    new_row = {"email": email, "theme": theme, "font_size": font_size, "accent": accent}
    found = False
    for index in range(len(all_rows)):
        if all_rows[index]["email"] == email:
            all_rows[index] = new_row
            found = True
    if not found:
        all_rows.append(new_row)
    write_rows("settings.csv", SETTINGS_FIELDS, all_rows)


# Find the next free id number (biggest id + 1).
def get_next_id(rows):
    biggest = 0
    for row in rows:
        try:
            number = int(row["id"])
        except ValueError:
            number = 0
        if number > biggest:
            biggest = number
    return biggest + 1


# =====================================================================
# SECTION 3 - USER PROFILE & AUTH
# =====================================================================

# Turn a password into a SHA-256 hash. Only the hash is saved, never the password.
def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


# Check that an email is a proper Gmail address like "rahul.k@gmail.com".
def is_valid_gmail(email):
    email = email.strip().lower()
    if email.count("@") != 1:
        return False
    parts = email.split("@")
    name_part = parts[0]
    domain_part = parts[1]
    if domain_part != "gmail.com" or len(name_part) == 0:
        return False
    for letter in name_part:
        if not (letter.isalnum() or letter == "."):
            return False
    return True


# Check that a phone number has exactly 10 digits.
def is_valid_phone(phone):
    phone = phone.strip()
    return len(phone) == 10 and phone.isdigit()


# Check all the registration fields. Returns an error message, or "" if all is fine.
def validate_registration(name, email, phone, year, password):
    if name.strip() == "":
        return "Please enter your name."
    if not is_valid_gmail(email):
        return "Invalid Gmail format"
    if not is_valid_phone(phone):
        return "Phone number must be exactly 10 digits."
    if year not in ["1", "2", "3", "4", "5"]:
        return "Please choose your year of study (1 to 5)."
    if len(password) < 6:
        return "Password must be at least 6 characters long."
    if find_user(email.strip().lower()) is not None:
        return "An account with this Gmail already exists. Please sign in."
    return ""


# Create a new user in users.csv. Returns an error message, or "" if successful.
def register_user(name, email, phone, year, password):
    error = validate_registration(name, email, phone, year, password)
    if error != "":
        return error
    users = load_users()
    users.append({
        "name": name.strip(),
        "email": email.strip().lower(),
        "phone": phone.strip(),
        "year": year,
        "password_hash": hash_password(password),
        "streak": "0",
        "last_active": "",
    })
    save_users(users)
    return ""


# Check a Gmail + password pair. Returns True if they are correct.
def check_login(email, password):
    user = find_user(email.strip().lower())
    if user is None:
        return False
    return user["password_hash"] == hash_password(password)


# Update the Activity Streak (called on login and when a task is completed).
#   active already today  -> no change
#   last active yesterday -> streak + 1
#   older than that       -> streak starts again at 1
def update_streak(email):
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    users = load_users()
    for user in users:
        if user["email"] == email:
            if user["last_active"] == today:
                return
            if user["last_active"] == yesterday:
                user["streak"] = str(int(user["streak"]) + 1)
            else:
                user["streak"] = "1"
            user["last_active"] = today
    save_users(users)


# The streak to SHOW: if the user missed a day, the chain is broken, so 0.
def get_streak(user):
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    if user["last_active"] == today or user["last_active"] == yesterday:
        try:
            return int(user["streak"])
        except ValueError:
            return 0
    return 0


# =====================================================================
# SECTION 4 - SMART PRIORITY SCHEDULER
# =====================================================================

# Priority score S_i of one task.
#   weight = W_i (1-10), days_left = T_i, hours = D_i
# There is NO division in this formula, so division by zero can never happen.
# A deadline of today (0 days) or an overdue task uses 0,
# which gives the maximum urgency: (10 - 0) * 0.4 = 4.0
def calculate_priority(weight, days_left, hours):
    if days_left < 0:
        days_left = 0
    urgency = MAX_DAYS - min(days_left, MAX_DAYS)
    score = (weight * WEIGHT_FACTOR) + (urgency * URGENCY_FACTOR) + (hours * HOURS_FACTOR)
    return round(score, 2)   # round() removes tiny errors like 7.000000000000001


# Number of days from today until a date written as "YYYY-MM-DD".
def days_until(date_text):
    target = datetime.strptime(date_text, "%Y-%m-%d").date()
    return (target - date.today()).days


# Read a date typed by the user. Two ways are allowed:
#   "2026-12-05"  -> that date
#   "2"           -> 2 days from today ("0" means today)
# Raises ValueError if the text is neither.
def parse_date_text(text):
    text = text.strip()
    if text.isdigit():
        return date.today() + timedelta(days=int(text))
    return datetime.strptime(text, "%Y-%m-%d").date()


# Helper for sort(): tells Python to sort tasks by their score.
def get_score(task):
    return task["score"]


# Keep only PENDING tasks, give each a score, sort highest score first.
def get_sorted_pending(tasks):
    pending = []
    for task in tasks:
        if task["status"] != "pending":
            continue
        try:
            days_left = days_until(task["deadline"])
            weight = int(task["weight"])
            hours = float(task["hours"])
        except ValueError:
            continue    # a damaged row is skipped instead of crashing
        scored = dict(task)
        scored["days_left"] = days_left
        scored["score"] = calculate_priority(weight, days_left, hours)
        pending.append(scored)
    pending.sort(key=get_score, reverse=True)
    return pending


# Build today's study plan (pseudocode steps 7 to 9).
# Give time to the sorted tasks one by one until the hours run out.
# Returns: plan list, unplanned list, hours used.
def generate_plan(sorted_tasks, available_hours):
    plan = []
    unplanned = []
    remaining = available_hours
    used = 0
    index = 0
    while index < len(sorted_tasks):
        task = sorted_tasks[index]
        needed = float(task["hours"])
        if remaining <= 0:
            # No time left: the whole task waits for another day.
            unplanned.append({"subject": task["subject"], "score": task["score"], "hours_left": needed})
        elif needed <= remaining:
            # Enough time: plan the full task.
            used = round(used + needed, 2)
            remaining = round(remaining - needed, 2)
            plan.append({"subject": task["subject"], "score": task["score"], "hours": needed,
                         "cumulative": used, "note": "Full task"})
        else:
            # Only part of the task fits today.
            used = round(used + remaining, 2)
            plan.append({"subject": task["subject"], "score": task["score"], "hours": remaining,
                         "cumulative": used, "note": "Partly planned"})
            unplanned.append({"subject": task["subject"], "score": task["score"],
                              "hours_left": round(needed - remaining, 2)})
            remaining = 0
        index = index + 1
    return plan, unplanned, used


# True if the hours of one day are more than the burnout limit (8).
def is_overloaded(total_hours):
    return total_hours > BURNOUT_LIMIT


# Add up pending hours that fall due on each date (overload / conflict check).
def hours_by_deadline(pending_tasks):
    totals = {}
    for task in pending_tasks:
        day = task["deadline"]
        if day in totals:
            totals[day] = totals[day] + float(task["hours"])
        else:
            totals[day] = float(task["hours"])
    result = []
    for day in sorted(totals):
        hours = round(totals[day], 2)
        result.append({"date": day, "hours": hours, "overloaded": is_overloaded(hours)})
    return result


# Exam Readiness Score (0 to 100).
#   completion = % of syllabus finished, days_left = days until the exam
#   time_factor = min(days_left, 30) / 30        (0 = no time left, 1 = a month or more)
#   readiness   = completion + (100 - completion) * time_factor * 0.5
# In simple words: what you have finished counts fully, and the time left
# can cover at most HALF of the unfinished part (you still have to study it).
# Examples: 100% done -> 100,  0% done & exam today -> 0,  60% done & 7 days left -> 64.7
# We divide only by the fixed number 30, so division by zero is impossible.
def calculate_readiness(completion, days_left):
    if days_left < 0:
        days_left = 0
    if completion < 0:
        completion = 0
    if completion > 100:
        completion = 100
    time_factor = min(days_left, 30) / 30
    readiness = completion + (100 - completion) * time_factor * 0.5
    return round(readiness, 1)


# Alert if readiness is below 60 AND the exam is within 7 days.
def needs_readiness_alert(readiness, days_left):
    return readiness < 60 and 0 <= days_left <= 7


# Check the Add/Edit Task input. Returns (error_message, task_dictionary).
def validate_task(subject, weight_text, deadline_text, hours_text):
    subject = subject.strip()
    if subject == "" or weight_text.strip() == "" or deadline_text.strip() == "" or hours_text.strip() == "":
        return "Please fill in all the fields.", None
    if len(subject) > 60:
        return "Subject name is too long (maximum 60 letters).", None
    try:
        weight = int(weight_text.strip())
    except ValueError:
        return "Weightage must be a whole number from 1 to 10 (for example 7).", None
    if weight < 1 or weight > 10:
        return "Weightage must be between 1 and 10.", None
    try:
        deadline = parse_date_text(deadline_text)
    except ValueError:
        return "Deadline must be a date like 2026-12-05, or a number of days like 2.", None
    if deadline < date.today():
        return "Deadline cannot be in the past.", None
    try:
        hours = float(hours_text.strip())
    except ValueError:
        return "Hours must be a number, for example 2 or 1.5.", None
    if not (0 < hours <= 24):      # also rejects negative numbers, 0 and "nan"
        return "Hours must be more than 0 and at most 24.", None
    task = {"subject": subject, "weight": str(weight), "deadline": deadline.isoformat(), "hours": str(hours)}
    return "", task


# Check the "available study hours" box. Returns (error_message, hours).
def validate_available_hours(text):
    try:
        hours = float(text.strip())
    except ValueError:
        return "Please enter your available hours as a number, for example 6.", 0
    if not (0 < hours <= 24):
        return "Available hours must be more than 0 and at most 24.", 0
    return "", hours


# Check a syllabus completion percentage. Returns (error_message, completion).
def validate_completion(text):
    try:
        completion = float(text.strip())
    except ValueError:
        return "Syllabus completion must be a number from 0 to 100.", 0
    if not (0 <= completion <= 100):
        return "Syllabus completion must be between 0 and 100.", 0
    return "", completion


# Check the Add Exam input. Returns (error_message, exam_dictionary).
def validate_exam(subject, date_text, completion_text):
    subject = subject.strip()
    if subject == "" or date_text.strip() == "" or completion_text.strip() == "":
        return "Please fill in all the exam fields.", None
    try:
        exam_date = parse_date_text(date_text)
    except ValueError:
        return "Exam date must be a date like 2026-12-05, or a number of days like 10.", None
    if exam_date < date.today():
        return "Exam date cannot be in the past.", None
    error, completion = validate_completion(completion_text)
    if error != "":
        return error, None
    return "", {"subject": subject, "exam_date": exam_date.isoformat(), "completion": str(completion)}


# Build the exam list of a user with days left, readiness and alert flag added.
def build_exam_rows(email):
    rows = []
    for exam in load_exams_for(email):
        try:
            days_left = days_until(exam["exam_date"])
            completion = float(exam["completion"])
        except ValueError:
            continue
        row = dict(exam)
        row["days_left"] = days_left
        row["readiness"] = calculate_readiness(completion, days_left)
        row["alert"] = needs_readiness_alert(row["readiness"], days_left)
        rows.append(row)
    return rows


# Priority level shown in the tables: High (7+), Medium (5 to 7), Low (below 5).
def priority_level(score):
    if score >= 7:
        return "High"
    if score >= 5:
        return "Medium"
    return "Low"


# The formula as text, built from the numbers above (so it is always correct).
def formula_text():
    return ("S = (W x " + str(WEIGHT_FACTOR) + ") + ((10 - min(T, " + str(MAX_DAYS) + ")) x "
            + str(URGENCY_FACTOR) + ") + (D x " + str(HOURS_FACTOR) + ")")


# =====================================================================
# SECTION 5 - THEME AND DESIGN HELPERS
# Colours, fonts and ready-made pieces (buttons, cards, banners, tables)
# so every screen looks the same and modern.
# =====================================================================

# Colours of the Light and Dark themes.
THEMES = {
    "light": {"bg": "#f3f4fb", "card": "#ffffff", "text": "#1f2333", "muted": "#6b7280",
              "border": "#e3e6f0", "entry": "#f7f8fc", "stripe": "#f8f9fd",
              "sidebar": "#1f2235", "sidebar_text": "#c9cbe0"},
    "dark":  {"bg": "#12141c", "card": "#1c1f2b", "text": "#e8eaf3", "muted": "#9aa0b4",
              "border": "#2c3040", "entry": "#252938", "stripe": "#212534",
              "sidebar": "#0b0d13", "sidebar_text": "#a4a9c0"},
}

# Ready-made accent colours shown as round swatches in Settings.
ACCENT_PRESETS = ["#6c5ce7", "#0984e3", "#00a884", "#e17055", "#e84393", "#8e44ad"]

# Status colours (same in both themes).
RED = "#e5484d"
ORANGE = "#f59e0b"
GREEN = "#22a06b"
BLUE = "#0984e3"

# Font sizes (in points) for small / medium / large.
FONT_SIZES = {"small": 10, "medium": 11, "large": 13}

# A clean font that exists on each operating system.
if sys.platform == "win32":
    FONT_FAMILY = "Segoe UI"
elif sys.platform == "darwin":
    FONT_FAMILY = "Helvetica Neue"
else:
    FONT_FAMILY = "DejaVu Sans"

# ---------------------------------------------------------------------
# Values shared by the whole program (the "state" of the app).
# ---------------------------------------------------------------------
root = None                 # the main window
sidebar = None              # the dark menu on the left
canvas = None               # the scrollable page area
main_frame = None           # every screen is drawn inside this frame
scale = 1.0                 # screen zoom (bigger on high-resolution laptops)
current_email = ""          # Gmail of the logged-in user ("" = nobody)
current_settings = dict(DEFAULT_SETTINGS)
editing_task_id = ""        # id of the task being edited ("" = adding a new task)
scroll_buffer = 0           # adds up small touchpad movements for smooth scrolling

widgets = {}                # text boxes and tables of the current screen, by name
button_actions = {}         # clickable widget -> function to run when clicked
button_colours = {}         # clickable widget -> [normal colour, hover colour]
choice_info = {}            # choice "pill" widget -> [group, value]
choice_groups = {}          # group -> list of [pill widget, value]
selected_values = {}        # group -> value that is currently selected
banner_info = {}            # banner canvas -> [title, subtitle]


# ------------------------- Colour helpers ----------------------------

# "#6c5ce7" -> [108, 92, 231]
def hex_to_rgb(colour):
    return [int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)]


# [108, 92, 231] -> "#6c5ce7"
def rgb_to_hex(red, green, blue):
    return "#%02x%02x%02x" % (red, green, blue)


# Mix two colours. amount 0 = only colour1, amount 1 = only colour2.
def mix_colours(colour1, colour2, amount):
    first = hex_to_rgb(colour1)
    second = hex_to_rgb(colour2)
    result = []
    for index in range(3):
        result.append(int(first[index] + (second[index] - first[index]) * amount))
    return rgb_to_hex(result[0], result[1], result[2])


# White text on dark colours, dark text on light colours (easy to read).
def readable_text(background):
    rgb = hex_to_rgb(background)
    brightness = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000
    if brightness > 170:
        return "#1f2333"
    return "#ffffff"


# Colours of the current theme.
def get_colours():
    return THEMES.get(current_settings["theme"], THEMES["light"])


# The accent colour chosen by the user.
def accent():
    return current_settings["accent"]


# A font tuple like ("Segoe UI", 11, "bold"). extra makes it bigger or smaller.
def get_font(extra=0, bold=False):
    size = FONT_SIZES.get(current_settings["font_size"], 11) + extra
    if bold:
        return (FONT_FAMILY, size, "bold")
    return (FONT_FAMILY, size)


# Multiply a pixel size by the screen zoom, so things look right on every laptop.
def px(number):
    return int(number * scale)


# ------------------------ Clickable widgets --------------------------
# We build buttons from Labels (not tk.Button) because Labels show our
# colours on Windows, Mac and Linux, and we can add a hover effect.

# Make any widget clickable, with a hover colour.
def make_clickable(widget, command, normal_colour, hover_colour):
    button_actions[str(widget)] = command
    button_colours[str(widget)] = [normal_colour, hover_colour]
    widget.configure(cursor="hand2")
    widget.bind("<Button-1>", on_button_click)
    widget.bind("<Enter>", on_button_enter)
    widget.bind("<Leave>", on_button_leave)


# Runs when a clickable widget is clicked.
def on_button_click(event):
    action = button_actions.get(str(event.widget))
    if action is not None:
        action()


# Runs when the mouse moves onto a clickable widget: use the hover colour.
def on_button_enter(event):
    colours = button_colours.get(str(event.widget))
    if colours is not None:
        try:
            event.widget.configure(bg=colours[1])
        except (tk.TclError, AttributeError):
            pass


# Runs when the mouse leaves a clickable widget: back to the normal colour.
def on_button_leave(event):
    colours = button_colours.get(str(event.widget))
    if colours is not None:
        try:
            event.widget.configure(bg=colours[0])
        except (tk.TclError, AttributeError):
            pass


# A rounded-looking flat button. kind: "primary", "danger", "success" or "light".
def make_button(parent, text, command, kind="primary"):
    colours = get_colours()
    if kind == "danger":
        background = RED
    elif kind == "success":
        background = GREEN
    elif kind == "light":
        background = colours["entry"]
    else:
        background = accent()
    if kind == "light":
        text_colour = colours["text"]
    else:
        text_colour = readable_text(background)
    button = tk.Label(parent, text=text, bg=background, fg=text_colour,
                      font=get_font(0, True), padx=px(16), pady=px(7))
    make_clickable(button, command, background, mix_colours(background, "#000000", 0.15))
    return button


# ---------------------- Choice pills (selectors) ---------------------
# A row of small rounded options. Only one in the group can be selected.

# Create a row of pills. options is a list like [["1", "Year 1"], ["2", "Year 2"]].
def make_choice_row(parent, group, options, current):
    row = tk.Frame(parent, bg=parent.cget("bg"))
    choice_groups[group] = []
    selected_values[group] = current
    for option in options:
        pill = tk.Label(row, text=option[1], font=get_font(0, True), padx=px(14), pady=px(6), cursor="hand2")
        pill.pack(side="left", padx=(0, px(6)))
        pill.bind("<Button-1>", on_choice_click)
        choice_info[str(pill)] = [group, option[0]]
        choice_groups[group].append([pill, option[0]])
    colour_choice_row(group)
    return row


# Colour the pills of a group: the selected one gets the accent colour.
def colour_choice_row(group):
    colours = get_colours()
    for item in choice_groups[group]:
        pill = item[0]
        if item[1] == selected_values[group]:
            pill.configure(bg=accent(), fg=readable_text(accent()))
        else:
            pill.configure(bg=colours["entry"], fg=colours["text"])


# Runs when a pill (or a colour swatch) is clicked.
def on_choice_click(event):
    info = choice_info.get(str(event.widget))
    if info is not None:
        choose_value(info[0], info[1])


# Select a value. Theme, font size and accent are saved and applied at once.
def choose_value(group, value):
    selected_values[group] = value
    if group in ["theme", "font_size", "accent"]:
        apply_setting(group, value)
    else:
        colour_choice_row(group)


# ------------------------- Other pieces ------------------------------

# A text label. colour="" means the normal text colour of the theme.
def make_label(parent, text, bold=False, extra=0, colour=""):
    if colour == "":
        colour = get_colours()["text"]
    return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=colour,
                    font=get_font(extra, bold), justify="left", anchor="w")


# A smaller grey label for hints and explanations.
def make_hint(parent, text):
    label = make_label(parent, text, extra=-1, colour=get_colours()["muted"])
    label.configure(wraplength=px(700))
    return label


# A flat text box with a coloured outline that turns accent when you type in it.
def make_entry(parent, width=40, show=""):
    colours = get_colours()
    return tk.Entry(parent, width=width, show=show, bg=colours["entry"], fg=colours["text"],
                    insertbackground=colours["text"], font=get_font(1), relief="flat", bd=0,
                    highlightthickness=2, highlightbackground=colours["border"], highlightcolor=accent())


# A white (or dark) card with a thin border, used to group things.
def make_card(parent):
    colours = get_colours()
    return tk.Frame(parent, bg=colours["card"], highlightbackground=colours["border"],
                    highlightthickness=1, padx=px(20), pady=px(16))


# A label above a text box (modern form style). The box is saved in widgets[key].
def add_field(parent, label_text, key, value="", show="", hint=""):
    make_label(parent, label_text, bold=True, extra=-1).pack(anchor="w", pady=(px(8), px(2)))
    entry = make_entry(parent, show=show)
    entry.insert(0, value)
    entry.pack(anchor="w", ipady=px(6))
    if hint != "":
        make_hint(parent, hint).pack(anchor="w")
    widgets[key] = entry


# Draw a left-to-right colour gradient on a canvas.
def draw_gradient(drawing, width, height, colour1, colour2):
    bands = 80
    for number in range(bands):
        left = width * number / bands
        right = width * (number + 1) / bands + 1
        colour = mix_colours(colour1, colour2, number / (bands - 1))
        drawing.create_rectangle(left, 0, right, height, fill=colour, outline="")


# A colourful page banner with a title and a subtitle.
def make_banner(parent, title, subtitle, height=110):
    drawing = tk.Canvas(parent, height=px(height), highlightthickness=0, bd=0, bg=parent.cget("bg"))
    drawing.pack(fill="x", pady=(0, px(14)))
    banner_info[str(drawing)] = [title, subtitle]
    # The banner is drawn every time it changes size (for example when the window is resized).
    drawing.bind("<Configure>", on_banner_resize)
    return drawing


# Runs when a banner changes size: draw it again to fit.
def on_banner_resize(event):
    info = banner_info.get(str(event.widget))
    if info is None:
        return
    drawing = event.widget
    width = event.width
    height = event.height
    start = mix_colours(accent(), "#000000", 0.18)
    end = mix_colours(accent(), "#ffffff", 0.35)
    drawing.delete("all")
    draw_gradient(drawing, width, height, start, end)
    # Two soft decoration circles on the right.
    bubble = mix_colours(end, "#ffffff", 0.25)
    drawing.create_oval(width - px(190), -px(70), width + px(50), px(170), fill=bubble, outline="")
    drawing.create_oval(width - px(320), height - px(40), width - px(240), height + px(40),
                        fill=mix_colours(end, "#ffffff", 0.15), outline="")
    text_colour = readable_text(start)
    drawing.create_text(px(28), height / 2 - px(14), text=info[0], anchor="w",
                        fill=text_colour, font=get_font(10, True))
    drawing.create_text(px(30), height / 2 + px(20), text=info[1], anchor="w",
                        fill=text_colour, font=get_font(1))


# A coloured message box. kind is "danger", "warning" or "success".
def add_alert(parent, text, kind="danger"):
    colours = get_colours()
    if kind == "success":
        colour = GREEN
    elif kind == "warning":
        colour = ORANGE
    else:
        colour = RED
    box = tk.Frame(parent, bg=mix_colours(colours["card"], colour, 0.14))
    box.pack(fill="x", pady=px(4))
    tk.Frame(box, bg=colour, width=px(6)).pack(side="left", fill="y")
    tk.Label(box, text=text, bg=box.cget("bg"), fg=colour, font=get_font(0, True), justify="left",
             anchor="w", wraplength=px(760), padx=px(14), pady=px(10)).pack(side="left", fill="x")


# A horizontal progress bar (percent from 0 to 100).
def make_progress_bar(parent, percent, colour, width=260):
    if percent < 0:
        percent = 0
    if percent > 100:
        percent = 100
    bar = tk.Canvas(parent, width=px(width), height=px(12), bg=parent.cget("bg"), highlightthickness=0, bd=0)
    bar.create_rectangle(0, 0, px(width), px(12), fill=get_colours()["border"], outline="")
    if percent > 0:
        bar.create_rectangle(0, 0, px(width) * percent / 100, px(12), fill=colour, outline="")
    return bar


# Colour for a 0-100 value: green when good, orange when okay, red when low.
def level_colour(value):
    if value >= 75:
        return GREEN
    if value >= 60:
        return ORANGE
    return RED


# A table (ttk.Treeview). It is made tall enough to show every row,
# so the whole page scrolls smoothly with the touchpad.
def make_table(parent, columns, widths, row_count):
    colours = get_colours()
    height = row_count
    if height < 3:
        height = 3
    table = ttk.Treeview(parent, columns=columns, show="headings", height=height)
    for index in range(len(columns)):
        table.heading(columns[index], text=columns[index])
        table.column(columns[index], width=px(widths[index]), anchor="center")
    # Row colours: priority levels change the text colour, "odd" rows get a stripe.
    table.tag_configure("High", foreground=RED)
    table.tag_configure("Medium", foreground=ORANGE)
    table.tag_configure("Low", foreground=GREEN)
    table.tag_configure("odd", background=colours["stripe"])
    table.pack(fill="x", pady=px(8))
    return table


# Choose the tags for a table row: its priority level and the stripe.
def row_tags(level, row_number):
    if row_number % 2 == 1:
        return (level, "odd")
    return (level,)


# Apply the theme to ttk widgets (tables and the scrollbar).
def apply_ttk_style():
    colours = get_colours()
    style = ttk.Style()
    style.theme_use("clam")      # "clam" lets us change colours on every computer
    line_height = tkfont.Font(font=get_font()).metrics("linespace")
    style.configure("Treeview", background=colours["card"], foreground=colours["text"],
                    fieldbackground=colours["card"], font=get_font(), rowheight=line_height + px(14),
                    borderwidth=0)
    style.configure("Treeview.Heading", background=colours["entry"], foreground=accent(),
                    font=get_font(0, True), relief="flat", padding=px(6))
    style.map("Treeview.Heading", background=[("active", colours["border"])])
    style.map("Treeview", background=[("selected", accent())],
              foreground=[("selected", readable_text(accent()))])
    style.configure("Vertical.TScrollbar", background=colours["border"], troughcolor=colours["bg"],
                    bordercolor=colours["bg"], arrowcolor=colours["muted"], gripcount=0)


# Return the id of the selected row in a table, or "" if nothing is selected.
def get_selected_id(table_key):
    if table_key not in widgets:
        return ""
    selected = widgets[table_key].selection()
    if len(selected) == 0:
        return ""
    return selected[0]


# ------------------------ Sidebar menu -------------------------------

# Items of the sidebar menu (same as our flowchart's main menu).
def get_menu_items():
    return [["Dashboard", show_dashboard], ["Add Task", show_add_task_screen],
            ["View Tasks", show_view_tasks_screen], ["Generate Plan", show_plan_screen],
            ["Mark Complete", show_mark_complete_screen], ["Exam Readiness", show_exam_screen],
            ["Settings", show_settings_screen], ["Profile", show_profile_screen]]


# Draw the dark sidebar. The current page is highlighted.
def build_sidebar(active_title):
    colours = get_colours()
    for child in sidebar.winfo_children():
        child.destroy()
    sidebar.configure(bg=colours["sidebar"])

    # App name at the top.
    tk.Label(sidebar, text="Smart Study", bg=colours["sidebar"], fg="#ffffff",
             font=get_font(6, True), anchor="w", padx=px(22)).pack(fill="x", pady=(px(24), 0))
    tk.Label(sidebar, text="PLANNER", bg=colours["sidebar"], fg=accent(),
             font=get_font(-1, True), anchor="w", padx=px(23)).pack(fill="x", pady=(0, px(22)))

    # One row for each menu item.
    for item in get_menu_items():
        add_sidebar_item(sidebar, item[0], item[1], item[0] == active_title)

    # Streak and logout at the bottom.
    bottom = tk.Frame(sidebar, bg=colours["sidebar"])
    bottom.pack(side="bottom", fill="x", pady=px(16))
    user = find_user(current_email)
    if user is not None:
        tk.Label(bottom, text=user["name"], bg=colours["sidebar"], fg="#ffffff",
                 font=get_font(0, True), anchor="w", padx=px(22)).pack(fill="x")
        tk.Label(bottom, text="Streak: " + str(get_streak(user)) + " day(s)", bg=colours["sidebar"],
                 fg=colours["sidebar_text"], font=get_font(-1), anchor="w", padx=px(22)).pack(fill="x", pady=(0, px(10)))
    add_sidebar_item(bottom, "Logout", logout, False)
    add_sidebar_item(bottom, "Save & Exit", save_and_exit, False)


# One clickable row of the sidebar.
def add_sidebar_item(parent, text, command, active):
    colours = get_colours()
    row = tk.Frame(parent, bg=colours["sidebar"])
    row.pack(fill="x")
    strip_colour = colours["sidebar"]
    background = colours["sidebar"]
    text_colour = colours["sidebar_text"]
    if active:
        strip_colour = accent()
        background = mix_colours(colours["sidebar"], accent(), 0.22)
        text_colour = "#ffffff"
    tk.Frame(row, bg=strip_colour, width=px(5)).pack(side="left", fill="y")
    label = tk.Label(row, text=text, bg=background, fg=text_colour, font=get_font(0, active),
                     anchor="w", padx=px(18), pady=px(9))
    label.pack(side="left", fill="x", expand=True)
    make_clickable(label, command, background, mix_colours(colours["sidebar"], "#ffffff", 0.08))


# ----------------------- Starting a screen ---------------------------

# Remove the old screen and prepare a new one.
# show_menu=True shows the sidebar (after sign in).
# Returns the frame where the new screen should put its widgets.
def start_screen(title, show_menu):
    colours = get_colours()
    widgets.clear()
    button_actions.clear()
    button_colours.clear()
    choice_info.clear()
    choice_groups.clear()
    selected_values.clear()
    banner_info.clear()
    for child in main_frame.winfo_children():
        child.destroy()

    root.title("Smart Study Planner  -  " + title)
    root.configure(bg=colours["bg"])
    canvas.configure(bg=colours["bg"])
    main_frame.configure(bg=colours["bg"])
    apply_ttk_style()

    if show_menu:
        sidebar.grid()
        build_sidebar(title)
    else:
        sidebar.grid_remove()

    body = tk.Frame(main_frame, bg=colours["bg"], padx=px(28), pady=px(22))
    body.pack(fill="both", expand=True)
    canvas.yview_moveto(0)
    return body


# =====================================================================
# SECTION 6 - SCREENS OF THE APP
# =====================================================================

# ------------------------- Sign In / Register ------------------------

# A colourful welcome panel on the left side of Sign In and Register.
def make_welcome_panel(parent, height):
    width = px(360)
    panel = tk.Canvas(parent, width=width, height=px(height), highlightthickness=0, bd=0)
    start = mix_colours(accent(), "#000000", 0.2)
    end = mix_colours(accent(), "#ffffff", 0.3)
    draw_gradient(panel, width, px(height), start, end)
    panel.create_oval(-px(80), px(height) - px(170), px(150), px(height) + px(60),
                      fill=mix_colours(end, "#ffffff", 0.2), outline="")
    panel.create_oval(width - px(120), -px(60), width + px(60), px(120),
                      fill=mix_colours(end, "#ffffff", 0.15), outline="")
    colour = readable_text(start)
    panel.create_text(px(34), px(70), text="Smart Study", anchor="w", fill=colour, font=get_font(14, True))
    panel.create_text(px(34), px(112), text="Planner", anchor="w", fill=colour, font=get_font(14, True))
    panel.create_text(px(34), px(160), text="Plan smarter. Study better.", anchor="w", fill=colour, font=get_font(2))
    lines = ["Smart priority scores", "Daily study plans", "Burnout alerts", "Exam readiness tracker"]
    y = px(220)
    for line in lines:
        panel.create_oval(px(36), y - px(5), px(46), y + px(5), fill=colour, outline="")
        panel.create_text(px(58), y, text=line, anchor="w", fill=colour, font=get_font(1))
        y = y + px(34)
    return panel


# The Sign In screen (the first screen of the app).
def show_login_screen():
    body = start_screen("Sign In", False)
    holder = tk.Frame(body, bg=body.cget("bg"))
    holder.pack(pady=px(30))
    make_welcome_panel(holder, 470).grid(row=0, column=0, sticky="ns")

    card = make_card(holder)
    card.configure(padx=px(40), pady=px(36))
    card.grid(row=0, column=1, sticky="ns")
    make_label(card, "Welcome back", bold=True, extra=9).pack(anchor="w")
    make_hint(card, "Sign in to continue your study plan.").pack(anchor="w", pady=(0, px(10)))
    add_field(card, "Gmail", "login_email")
    add_field(card, "Password", "login_password", show="*")
    widgets["login_password"].bind("<Return>", on_enter_key_login)
    make_button(card, "Sign In", do_login).pack(fill="x", pady=(px(22), px(8)))
    make_button(card, "Create a new account", show_register_screen, "light").pack(fill="x")
    make_button(card, "Exit", save_and_exit, "light").pack(fill="x", pady=(px(8), 0))


# Pressing Enter in the password box also signs in.
def on_enter_key_login(event):
    do_login()


# Called when "Sign In" is clicked.
def do_login():
    global current_email, current_settings
    email = widgets["login_email"].get().strip().lower()
    password = widgets["login_password"].get()
    if email == "" or password == "":
        messagebox.showerror("Sign In", "Please enter your Gmail and password.")
        return
    if check_login(email, password):
        current_email = email
        current_settings = get_user_settings(email)
        update_streak(email)
        show_dashboard()
    else:
        messagebox.showerror("Sign In", "Wrong Gmail or password.")


# The Register screen.
def show_register_screen():
    body = start_screen("Register", False)
    holder = tk.Frame(body, bg=body.cget("bg"))
    holder.pack(pady=px(20))
    make_welcome_panel(holder, 600).grid(row=0, column=0, sticky="ns")

    card = make_card(holder)
    card.configure(padx=px(40), pady=px(28))
    card.grid(row=0, column=1, sticky="ns")
    make_label(card, "Create your account", bold=True, extra=7).pack(anchor="w")
    add_field(card, "Full name", "reg_name")
    add_field(card, "Gmail", "reg_email", hint="Example: yourname@gmail.com")
    add_field(card, "Phone", "reg_phone", hint="10 digits")
    make_label(card, "Year of study", bold=True, extra=-1).pack(anchor="w", pady=(px(8), px(4)))
    options = [["1", "1st"], ["2", "2nd"], ["3", "3rd"], ["4", "4th"], ["5", "5th"]]
    make_choice_row(card, "year", options, "").pack(anchor="w")
    add_field(card, "Password", "reg_password", show="*", hint="At least 6 characters")
    make_button(card, "Register", do_register).pack(fill="x", pady=(px(18), px(8)))
    make_button(card, "Back to Sign In", show_login_screen, "light").pack(fill="x")


# Called when "Register" is clicked.
def do_register():
    error = register_user(widgets["reg_name"].get(), widgets["reg_email"].get(), widgets["reg_phone"].get(),
                          selected_values.get("year", ""), widgets["reg_password"].get())
    if error != "":
        messagebox.showerror("Register", error)
        return
    messagebox.showinfo("Register", "Account created successfully. Please sign in.")
    show_login_screen()


# ----------------------------- Dashboard -----------------------------

# Good morning / afternoon / evening, depending on the time.
def get_greeting():
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


# One stat card: a coloured strip, a big number and a caption.
def add_stat_card(parent, column, number, caption, colour):
    card = make_card(parent)
    card.configure(padx=0, pady=0)
    card.grid(row=0, column=column, sticky="nsew", padx=px(6))
    parent.columnconfigure(column, weight=1)
    tk.Frame(card, bg=colour, height=px(5)).pack(fill="x")
    inside = tk.Frame(card, bg=card.cget("bg"), padx=px(18), pady=px(14))
    inside.pack(fill="both")
    make_label(inside, number, bold=True, extra=15, colour=colour).pack(anchor="w")
    make_label(inside, caption, colour=get_colours()["muted"]).pack(anchor="w")


# The main dashboard shown after login.
def show_dashboard():
    body = start_screen("Dashboard", True)
    user = find_user(current_email)
    tasks = load_tasks_for(current_email)
    pending = get_sorted_pending(tasks)
    exams = build_exam_rows(current_email)
    hours_done = 0
    for task in tasks:
        if task["status"] == "done":
            hours_done = hours_done + float(task["hours"])

    make_banner(body, get_greeting() + ", " + user["name"].split(" ")[0] + "!",
                date.today().strftime("%A, %d %B %Y") + "   |   Small steps every day add up.")

    # Four stat cards in one row.
    stats = tk.Frame(body, bg=body.cget("bg"))
    stats.pack(fill="x", pady=(0, px(12)))
    add_stat_card(stats, 0, str(get_streak(user)), "Day streak", accent())
    add_stat_card(stats, 1, str(len(pending)), "Pending tasks", ORANGE)
    add_stat_card(stats, 2, str(len(tasks) - count_pending(tasks)), "Completed tasks", GREEN)
    add_stat_card(stats, 3, str(round(hours_done, 1)), "Hours studied", BLUE)

    # Burnout alerts: more than 8 hours of work due on the same date.
    for day in hours_by_deadline(pending):
        if day["overloaded"]:
            add_alert(body, "Burnout warning: " + str(day["hours"]) + " hours of tasks are due on " + day["date"]
                      + " (over " + str(BURNOUT_LIMIT) + " hours, please reschedule).")
    # Readiness alerts: exam near and readiness low.
    for exam in exams:
        if exam["alert"]:
            add_alert(body, "Low readiness alert: " + exam["subject"] + " exam in " + str(exam["days_left"])
                      + " day(s), readiness only " + str(exam["readiness"]) + "/100.", "warning")

    # Two columns: top priorities (left) and exam readiness (right).
    columns = tk.Frame(body, bg=body.cget("bg"))
    columns.pack(fill="x", pady=px(8))
    columns.columnconfigure(0, weight=3)
    columns.columnconfigure(1, weight=2)

    left = make_card(columns)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, px(8)))
    make_label(left, "Top priorities", bold=True, extra=3).pack(anchor="w")
    make_hint(left, "Highest score first. Do these tasks first.").pack(anchor="w")
    if len(pending) == 0:
        make_label(left, "No pending tasks. Add your first task!", colour=get_colours()["muted"]).pack(anchor="w", pady=px(12))
    else:
        table = make_table(left, ["Subject", "Level", "Score", "Days left", "Hours"], [200, 90, 80, 90, 80], len(pending[:5]))
        row_number = 0
        for task in pending[:5]:
            level = priority_level(task["score"])
            table.insert("", "end", iid=task["id"], tags=row_tags(level, row_number),
                         values=(task["subject"], level, task["score"], task["days_left"], task["hours"]))
            row_number = row_number + 1
    make_button(left, "+ Add Task", show_add_task_screen).pack(anchor="w", pady=(px(8), 0))

    right = make_card(columns)
    right.grid(row=0, column=1, sticky="nsew", padx=(px(8), 0))
    make_label(right, "Exam readiness", bold=True, extra=3).pack(anchor="w")
    if len(exams) == 0:
        make_hint(right, "No exams added yet.").pack(anchor="w", pady=px(10))
    for exam in exams[:4]:
        line = tk.Frame(right, bg=right.cget("bg"))
        line.pack(fill="x", pady=(px(10), px(2)))
        make_label(line, exam["subject"], bold=True).pack(side="left")
        make_label(line, str(exam["readiness"]) + "/100", bold=True,
                   colour=level_colour(exam["readiness"])).pack(side="right")
        make_progress_bar(right, exam["readiness"], level_colour(exam["readiness"])).pack(anchor="w", fill="x")
    make_button(right, "Open Exam Readiness", show_exam_screen, "light").pack(anchor="w", pady=(px(14), 0))

    # Quick actions row (the main menu of the flowchart).
    actions = make_card(body)
    actions.pack(fill="x", pady=px(12))
    make_label(actions, "Quick actions", bold=True, extra=3).pack(anchor="w", pady=(0, px(8)))
    row = tk.Frame(actions, bg=actions.cget("bg"))
    row.pack(anchor="w")
    make_button(row, "View Tasks", show_view_tasks_screen).pack(side="left", padx=(0, px(8)))
    make_button(row, "Generate Plan", show_plan_screen).pack(side="left", padx=(0, px(8)))
    make_button(row, "Mark Complete", show_mark_complete_screen, "success").pack(side="left", padx=(0, px(8)))
    make_button(row, "Settings", show_settings_screen, "light").pack(side="left", padx=(0, px(8)))


# Count how many tasks are pending.
def count_pending(tasks):
    count = 0
    for task in tasks:
        if task["status"] == "pending":
            count = count + 1
    return count


# ------------------------- Add / Edit Task ---------------------------

# Add Task screen (empty form, deadline pre-filled with today's date).
def show_add_task_screen():
    global editing_task_id
    editing_task_id = ""
    build_task_form("Add Task", {"subject": "", "weight": "", "deadline": date.today().isoformat(), "hours": ""})


# The form used by both Add Task and Edit Task.
def build_task_form(title, values):
    body = start_screen(title, True)
    if editing_task_id == "":
        make_banner(body, title, "Add a topic to study. The planner will work out its priority.")
    else:
        make_banner(body, title, "Change the details and save. The score updates automatically.")

    card = make_card(body)
    card.pack(anchor="w", fill="x")
    add_field(card, "Subject / topic", "task_subject", values["subject"], hint="Example: Math - Integration")
    add_field(card, "Weightage / difficulty (1 to 10)", "task_weight", values["weight"], hint="10 = very hard or very important")
    add_field(card, "Deadline", "task_deadline", values["deadline"],
              hint="Type a date like 2026-12-05, or the number of days from today (0 = today, 2 = in two days)")
    add_field(card, "Estimated hours", "task_hours", values["hours"], hint="Example: 3 or 1.5")

    formula = tk.Frame(card, bg=get_colours()["entry"], padx=px(14), pady=px(10))
    formula.pack(fill="x", pady=px(16))
    make_label(formula, "Priority formula:  " + formula_text(), bold=True, extra=-1).pack(anchor="w")

    buttons = tk.Frame(card, bg=card.cget("bg"))
    buttons.pack(anchor="w")
    make_button(buttons, "Save Task", save_task_form).pack(side="left", padx=(0, px(8)))
    make_button(buttons, "Cancel", show_view_tasks_screen, "light").pack(side="left")


# Called when "Save Task" is clicked (for both adding and editing).
def save_task_form():
    error, checked = validate_task(widgets["task_subject"].get(), widgets["task_weight"].get(),
                                   widgets["task_deadline"].get(), widgets["task_hours"].get())
    if error != "":
        messagebox.showerror("Task", error)
        return

    tasks = load_tasks()
    if editing_task_id == "":
        # Adding a new task.
        checked["id"] = str(get_next_id(tasks))
        checked["email"] = current_email
        checked["status"] = "pending"
        tasks.append(checked)
    else:
        # Editing an existing task: copy the new values into it.
        for task in tasks:
            if task["id"] == editing_task_id and task["email"] == current_email:
                task["subject"] = checked["subject"]
                task["weight"] = checked["weight"]
                task["deadline"] = checked["deadline"]
                task["hours"] = checked["hours"]
    save_tasks(tasks)

    score = calculate_priority(int(checked["weight"]), days_until(checked["deadline"]), float(checked["hours"]))
    messagebox.showinfo("Task", "Task saved.\nPriority score S = " + str(score) + " (" + priority_level(score) + ")")
    show_view_tasks_screen()


# --------------------------- View Tasks ------------------------------

# View Tasks screen: pending tasks sorted by score, and completed tasks.
def show_view_tasks_screen():
    body = start_screen("View Tasks", True)
    tasks = load_tasks_for(current_email)
    pending = get_sorted_pending(tasks)
    make_banner(body, "Your Tasks", "Sorted by priority score. Click a row, then choose an action.")

    formula = make_card(body)
    formula.pack(fill="x", pady=(0, px(12)))
    make_label(formula, formula_text(), bold=True, extra=1, colour=accent()).pack(anchor="w")
    make_hint(formula, "W = weightage (1-10),  T = days left to deadline,  D = estimated hours.  "
                       "A deadline of today (T = 0) gets the maximum urgency.").pack(anchor="w")

    card = make_card(body)
    card.pack(fill="x", pady=px(6))
    make_label(card, "Pending tasks  (" + str(len(pending)) + ")", bold=True, extra=3).pack(anchor="w")
    table = make_table(card, ["Rank", "Subject", "Level", "W", "Deadline", "T (days)", "D (hours)", "Score"],
                       [60, 210, 90, 60, 120, 90, 90, 80], len(pending))
    rank = 1
    for task in pending:
        level = priority_level(task["score"])
        table.insert("", "end", iid=task["id"], tags=row_tags(level, rank - 1),
                     values=(rank, task["subject"], level, task["weight"], task["deadline"],
                             task["days_left"], task["hours"], task["score"]))
        rank = rank + 1
    widgets["pending_table"] = table

    buttons = tk.Frame(card, bg=card.cget("bg"))
    buttons.pack(anchor="w")
    make_button(buttons, "+ Add Task", show_add_task_screen).pack(side="left", padx=(0, px(8)))
    make_button(buttons, "Edit Selected", edit_selected_task, "light").pack(side="left", padx=(0, px(8)))
    make_button(buttons, "Mark Complete", complete_selected_task, "success").pack(side="left", padx=(0, px(8)))
    make_button(buttons, "Delete Selected", delete_selected_task, "danger").pack(side="left")

    completed = []
    for task in tasks:
        if task["status"] == "done":
            completed.append(task)
    done_card = make_card(body)
    done_card.pack(fill="x", pady=px(12))
    make_label(done_card, "Completed tasks  (" + str(len(completed)) + ")", bold=True, extra=3).pack(anchor="w")
    done_table = make_table(done_card, ["Subject", "Deadline", "Hours"], [300, 150, 100], len(completed))
    row_number = 0
    for task in completed:
        done_table.insert("", "end", iid=task["id"], tags=row_tags("Low", row_number),
                          values=(task["subject"], task["deadline"], task["hours"]))
        row_number = row_number + 1
    widgets["done_table"] = done_table
    make_hint(done_card, "To delete a completed task, click it and press Delete Selected above.").pack(anchor="w")

    widgets["refresh"] = show_view_tasks_screen    # the screen to reload after a change


# Called when "Edit Selected" is clicked.
def edit_selected_task():
    global editing_task_id
    task_id = get_selected_id("pending_table")
    if task_id == "":
        messagebox.showwarning("Edit", "Please click a pending task in the table first.")
        return
    for task in load_tasks():
        if task["id"] == task_id and task["email"] == current_email:
            editing_task_id = task_id
            build_task_form("Edit Task", task)
            return


# Called when "Mark Complete" is clicked (on View Tasks or Mark Complete screen).
def complete_selected_task():
    task_id = get_selected_id("pending_table")
    if task_id == "":
        messagebox.showwarning("Mark Complete", "Please click a pending task in the table first.")
        return
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id and task["email"] == current_email:
            task["status"] = "done"
    save_tasks(tasks)
    update_streak(current_email)
    messagebox.showinfo("Mark Complete", "Well done! Task marked as complete.")
    widgets["refresh"]()


# Called when "Delete Selected" is clicked.
def delete_selected_task():
    task_id = get_selected_id("pending_table")
    if task_id == "":
        task_id = get_selected_id("done_table")
    if task_id == "":
        messagebox.showwarning("Delete", "Please click a task in one of the tables first.")
        return
    if not messagebox.askyesno("Delete", "Are you sure you want to delete this task?"):
        return
    kept = []
    for task in load_tasks():
        if not (task["id"] == task_id and task["email"] == current_email):
            kept.append(task)
    save_tasks(kept)
    widgets["refresh"]()


# -------------------------- Mark Complete ----------------------------

# Mark Complete screen: pending tasks with one big button.
def show_mark_complete_screen():
    body = start_screen("Mark Complete", True)
    pending = get_sorted_pending(load_tasks_for(current_email))
    make_banner(body, "Mark Complete", "Finished something? Tick it off and keep your streak going!")
    card = make_card(body)
    card.pack(fill="x")
    if len(pending) == 0:
        make_label(card, "Nothing left to complete. Great work!", bold=True, extra=2, colour=GREEN).pack(anchor="w")
    else:
        make_hint(card, "Click a task, then press the green button.").pack(anchor="w")
        table = make_table(card, ["Subject", "Level", "Deadline", "Hours", "Score"], [260, 100, 140, 100, 100], len(pending))
        row_number = 0
        for task in pending:
            level = priority_level(task["score"])
            table.insert("", "end", iid=task["id"], tags=row_tags(level, row_number),
                         values=(task["subject"], level, task["deadline"], task["hours"], task["score"]))
            row_number = row_number + 1
        widgets["pending_table"] = table
        make_button(card, "Mark Selected as Complete", complete_selected_task, "success").pack(anchor="w", pady=(px(4), 0))
    widgets["refresh"] = show_mark_complete_screen


# -------------------------- Generate Plan ----------------------------

# Generate Plan screen: ask for available hours, then show the plan.
def show_plan_screen():
    body = start_screen("Generate Plan", True)
    make_banner(body, "Generate Today's Plan", "Tell us your free hours. We fill them with your highest-priority tasks.")
    card = make_card(body)
    card.pack(fill="x")
    add_field(card, "Study hours available today", "plan_hours", hint="Example: 6   (more than "
              + str(BURNOUT_LIMIT) + " hours in a day gives a burnout warning)")
    widgets["plan_hours"].bind("<Return>", on_enter_key_plan)
    make_button(card, "Generate Plan", generate_plan_clicked).pack(anchor="w", pady=(px(14), 0))

    # Empty area where the plan will appear.
    result_area = tk.Frame(body, bg=body.cget("bg"))
    result_area.pack(fill="x", pady=px(10))
    widgets["plan_area"] = result_area


# Pressing Enter in the hours box also makes the plan.
def on_enter_key_plan(event):
    generate_plan_clicked()


# Called when "Generate Plan" is clicked.
def generate_plan_clicked():
    error, available = validate_available_hours(widgets["plan_hours"].get())
    if error != "":
        messagebox.showerror("Generate Plan", error)
        return
    pending = get_sorted_pending(load_tasks_for(current_email))
    plan, unplanned, used = generate_plan(pending, available)

    # Clear the old result and draw the new one.
    area = widgets["plan_area"]
    for child in area.winfo_children():
        child.destroy()

    if is_overloaded(used):
        add_alert(area, "Burnout warning: over " + str(BURNOUT_LIMIT) + " hours, please reschedule.  "
                        "(Today's plan has " + str(used) + " hours.)")

    # Three small summary cards.
    summary = tk.Frame(area, bg=area.cget("bg"))
    summary.pack(fill="x", pady=px(6))
    add_stat_card(summary, 0, str(available), "Hours available", BLUE)
    add_stat_card(summary, 1, str(used), "Hours planned", accent())
    add_stat_card(summary, 2, str(round(available - used, 2)), "Hours free", GREEN)

    # Daily load bar compared with the safe limit.
    load = make_card(area)
    load.pack(fill="x", pady=px(8))
    if used > BURNOUT_LIMIT:
        load_colour = RED
    elif used > BURNOUT_LIMIT - 2:
        load_colour = ORANGE
    else:
        load_colour = GREEN
    make_label(load, "Daily load: " + str(used) + " of " + str(BURNOUT_LIMIT) + " safe hours", bold=True,
               colour=load_colour).pack(anchor="w")
    make_progress_bar(load, used / BURNOUT_LIMIT * 100, load_colour, 600).pack(anchor="w", pady=(px(6), 0))

    card = make_card(area)
    card.pack(fill="x", pady=px(8))
    make_label(card, "Today's study plan", bold=True, extra=3).pack(anchor="w")
    if len(plan) == 0:
        make_hint(card, "No pending tasks to plan. Add some tasks first.").pack(anchor="w")
    else:
        table = make_table(card, ["Order", "Subject", "Level", "Hours Given", "Cumulative Hours", "Note"],
                           [70, 230, 90, 110, 140, 130], len(plan))
        order = 1
        for item in plan:
            level = priority_level(item["score"])
            table.insert("", "end", tags=row_tags(level, order - 1),
                         values=(order, item["subject"], level, item["hours"], item["cumulative"], item["note"]))
            order = order + 1

    rest = make_card(area)
    rest.pack(fill="x", pady=px(8))
    make_label(rest, "Remaining tasks (not planned today)", bold=True, extra=3).pack(anchor="w")
    if len(unplanned) == 0:
        make_label(rest, "All pending tasks fit into today's plan.", bold=True, colour=GREEN).pack(anchor="w", pady=px(6))
    else:
        rest_table = make_table(rest, ["Subject", "Score", "Hours Still Needed"], [300, 100, 160], len(unplanned))
        row_number = 0
        for item in unplanned:
            rest_table.insert("", "end", tags=row_tags(priority_level(item["score"]), row_number),
                              values=(item["subject"], item["score"], item["hours_left"]))
            row_number = row_number + 1

    # The warning pop-up (modal) for burnout, as in our test case 3.
    if is_overloaded(used):
        messagebox.showwarning("Burnout Warning", "Burnout warning: over " + str(BURNOUT_LIMIT)
                               + " hours, please reschedule.\nToday's plan has " + str(used) + " hours.")


# ------------------------- Exam Readiness ----------------------------

# Exam Readiness screen: add exams, update syllabus %, see the score.
def show_exam_screen():
    body = start_screen("Exam Readiness", True)
    exams = build_exam_rows(current_email)
    make_banner(body, "Exam Readiness", "See how ready you are, and get an alert when an exam is close.")

    for exam in exams:
        if exam["alert"]:
            add_alert(body, "Low readiness alert: " + exam["subject"] + " exam in " + str(exam["days_left"])
                      + " day(s), readiness only " + str(exam["readiness"]) + "/100. Study this first!")

    info = make_card(body)
    info.pack(fill="x", pady=(px(4), px(12)))
    make_label(info, "Readiness = C + (100 - C) x (min(days left, 30) / 30) x 0.5", bold=True, colour=accent()).pack(anchor="w")
    make_hint(info, "C = syllabus completed (%). Finished work counts fully; the time left can cover at most "
                    "half of the rest. You get an alert if readiness is below 60 and the exam is within 7 days.").pack(anchor="w")

    card = make_card(body)
    card.pack(fill="x")
    make_label(card, "Your exams", bold=True, extra=3).pack(anchor="w")
    for exam in exams:
        line = tk.Frame(card, bg=card.cget("bg"))
        line.pack(fill="x", pady=(px(8), px(2)))
        make_label(line, exam["subject"] + "   (" + exam["exam_date"] + ")", bold=True).pack(side="left")
        make_label(line, str(exam["readiness"]) + "/100", bold=True, colour=level_colour(exam["readiness"])).pack(side="right")
        make_progress_bar(card, exam["readiness"], level_colour(exam["readiness"]), 600).pack(anchor="w", fill="x")

    table = make_table(card, ["Subject", "Exam Date", "Days Left", "Syllabus Done (%)", "Readiness", "Status"],
                       [200, 120, 100, 150, 110, 120], len(exams))
    row_number = 0
    for exam in exams:
        if exam["alert"]:
            status = "LOW - ALERT"
            level = "High"           # red text
        elif exam["readiness"] >= 75:
            status = "Good"
            level = "Low"            # green text
        else:
            status = "Keep going"
            level = "Medium"         # orange text
        table.insert("", "end", iid=exam["id"], tags=row_tags(level, row_number),
                     values=(exam["subject"], exam["exam_date"], exam["days_left"], exam["completion"],
                             str(exam["readiness"]) + "/100", status))
        row_number = row_number + 1
    widgets["exam_table"] = table

    update = tk.Frame(card, bg=card.cget("bg"))
    update.pack(fill="x")
    add_field(update, "New syllabus % for the selected exam", "exam_new_completion", hint="Click an exam in the table first")
    buttons = tk.Frame(card, bg=card.cget("bg"))
    buttons.pack(anchor="w", pady=(px(10), 0))
    make_button(buttons, "Update Progress", update_selected_exam).pack(side="left", padx=(0, px(8)))
    make_button(buttons, "Delete Selected", delete_selected_exam, "danger").pack(side="left")

    form = make_card(body)
    form.pack(fill="x", pady=px(12))
    make_label(form, "Add an exam", bold=True, extra=3).pack(anchor="w")
    add_field(form, "Subject", "exam_subject")
    add_field(form, "Exam date", "exam_date", hint="A date like 2026-12-15, or the number of days from today")
    add_field(form, "Syllabus completed (%)", "exam_completion", hint="0 to 100")
    make_button(form, "+ Add Exam", add_exam_clicked).pack(anchor="w", pady=(px(14), 0))


# Show a pop-up if the given exam has low readiness and is near.
def warn_if_exam_not_ready(subject, exam_date, completion):
    days_left = days_until(exam_date)
    readiness = calculate_readiness(completion, days_left)
    if needs_readiness_alert(readiness, days_left):
        messagebox.showwarning("Readiness Alert", subject + " exam is in " + str(days_left)
                               + " day(s) and readiness is only " + str(readiness) + "/100.")


# Called when "Add Exam" is clicked.
def add_exam_clicked():
    error, exam = validate_exam(widgets["exam_subject"].get(), widgets["exam_date"].get(),
                                widgets["exam_completion"].get())
    if error != "":
        messagebox.showerror("Exam", error)
        return
    exams = load_exams()
    exam["id"] = str(get_next_id(exams))
    exam["email"] = current_email
    exams.append(exam)
    save_exams(exams)
    warn_if_exam_not_ready(exam["subject"], exam["exam_date"], float(exam["completion"]))
    show_exam_screen()


# Called when "Update Progress" is clicked: change the syllabus % of the selected exam.
def update_selected_exam():
    exam_id = get_selected_id("exam_table")
    if exam_id == "":
        messagebox.showwarning("Exam", "Please click an exam in the table first.")
        return
    error, completion = validate_completion(widgets["exam_new_completion"].get())
    if error != "":
        messagebox.showerror("Exam", error)
        return
    exams = load_exams()
    for exam in exams:
        if exam["id"] == exam_id and exam["email"] == current_email:
            exam["completion"] = str(completion)
    save_exams(exams)
    show_exam_screen()


# Called when "Delete Selected" is clicked on the exam screen.
def delete_selected_exam():
    exam_id = get_selected_id("exam_table")
    if exam_id == "":
        messagebox.showwarning("Exam", "Please click an exam in the table first.")
        return
    if not messagebox.askyesno("Delete", "Delete this exam?"):
        return
    kept = []
    for exam in load_exams():
        if not (exam["id"] == exam_id and exam["email"] == current_email):
            kept.append(exam)
    save_exams(kept)
    show_exam_screen()


# ---------------------------- Settings -------------------------------

# Settings screen. Every choice is saved and applied immediately (real time).
def show_settings_screen():
    body = start_screen("Settings", True)
    colours = get_colours()
    make_banner(body, "Settings", "Make the planner yours. Changes are saved and applied instantly.")

    card = make_card(body)
    card.pack(fill="x")

    make_label(card, "Theme", bold=True, extra=2).pack(anchor="w")
    make_hint(card, "Light is bright and clean. Dark is easy on the eyes at night.").pack(anchor="w", pady=(0, px(6)))
    make_choice_row(card, "theme", [["light", "Light"], ["dark", "Dark"]], current_settings["theme"]).pack(anchor="w")

    make_label(card, "Font size", bold=True, extra=2).pack(anchor="w", pady=(px(20), 0))
    make_hint(card, "Bigger text is easier to read.").pack(anchor="w", pady=(0, px(6)))
    make_choice_row(card, "font_size", [["small", "Small"], ["medium", "Medium"], ["large", "Large"]],
                    current_settings["font_size"]).pack(anchor="w")

    make_label(card, "Accent colour", bold=True, extra=2).pack(anchor="w", pady=(px(20), 0))
    make_hint(card, "Click a colour, or choose any colour you like.").pack(anchor="w", pady=(0, px(6)))
    swatches = tk.Frame(card, bg=card.cget("bg"))
    swatches.pack(anchor="w")
    for colour in ACCENT_PRESETS:
        add_colour_swatch(swatches, colour)
    make_button(swatches, "Custom colour...", choose_colour, "light").pack(side="left", padx=(px(10), 0))

    # A small preview so the user can see the look.
    preview = make_card(body)
    preview.pack(fill="x", pady=px(14))
    make_label(preview, "Preview", bold=True, extra=2).pack(anchor="w")
    make_label(preview, "This is how text looks with your settings.", colour=colours["text"]).pack(anchor="w", pady=px(4))
    make_progress_bar(preview, 70, accent(), 400).pack(anchor="w", pady=px(6))
    row = tk.Frame(preview, bg=preview.cget("bg"))
    row.pack(anchor="w", pady=(px(6), 0))
    make_button(row, "Primary button", show_settings_screen).pack(side="left", padx=(0, px(8)))
    make_button(row, "Light button", show_settings_screen, "light").pack(side="left")


# One round-looking colour square. The selected colour gets an outline.
def add_colour_swatch(parent, colour):
    outline = parent.cget("bg")
    if colour.lower() == accent().lower():
        outline = get_colours()["text"]
    swatch = tk.Label(parent, text="", width=4, height=2, bg=colour, cursor="hand2",
                      highlightthickness=3, highlightbackground=outline)
    swatch.pack(side="left", padx=(0, px(8)))
    swatch.bind("<Button-1>", on_choice_click)
    choice_info[str(swatch)] = ["accent", colour]


# Called when "Custom colour..." is clicked: open Tkinter's colour chooser.
def choose_colour():
    result = colorchooser.askcolor(initialcolor=accent(), title="Choose accent colour")
    # askcolor returns (rgb, "#rrggbb"), or (None, None) if the user pressed Cancel.
    if result[1] is not None:
        apply_setting("accent", result[1])


# Save one setting and redraw the screen with the new look straight away.
def apply_setting(name, value):
    global current_settings
    new_settings = dict(current_settings)
    new_settings[name] = value
    save_user_settings(current_email, new_settings["theme"], new_settings["font_size"], new_settings["accent"])
    current_settings = get_user_settings(current_email)
    show_settings_screen()


# ---------------------------- Profile --------------------------------

# Profile screen: a round avatar with initials, details and numbers.
def show_profile_screen():
    body = start_screen("Profile", True)
    user = find_user(current_email)
    tasks = load_tasks_for(current_email)
    hours_done = 0
    for task in tasks:
        if task["status"] == "done":
            hours_done = hours_done + float(task["hours"])
    make_banner(body, "My Profile", "Your details and your study progress.")

    card = make_card(body)
    card.pack(fill="x")

    # Round avatar with the first letters of the name.
    initials = ""
    for word in user["name"].split()[:2]:
        initials = initials + word[0].upper()
    avatar = tk.Canvas(card, width=px(96), height=px(96), bg=card.cget("bg"), highlightthickness=0)
    avatar.create_oval(px(2), px(2), px(94), px(94), fill=accent(), outline="")
    avatar.create_text(px(48), px(48), text=initials, fill=readable_text(accent()), font=get_font(14, True))
    avatar.grid(row=0, column=0, rowspan=3, padx=(0, px(20)), sticky="n")
    make_label(card, user["name"], bold=True, extra=8).grid(row=0, column=1, sticky="w")
    make_label(card, user["email"], colour=get_colours()["muted"]).grid(row=1, column=1, sticky="w")
    make_label(card, "Year " + user["year"] + " student", colour=accent(), bold=True).grid(row=2, column=1, sticky="w")

    stats = tk.Frame(body, bg=body.cget("bg"))
    stats.pack(fill="x", pady=px(14))
    add_stat_card(stats, 0, str(get_streak(user)), "Day streak", accent())
    add_stat_card(stats, 1, str(count_pending(tasks)), "Pending tasks", ORANGE)
    add_stat_card(stats, 2, str(len(tasks) - count_pending(tasks)), "Completed tasks", GREEN)
    add_stat_card(stats, 3, str(round(hours_done, 1)), "Hours studied", BLUE)

    details = make_card(body)
    details.pack(fill="x")
    rows = [["Phone", user["phone"]], ["Last active", user["last_active"]],
            ["Activity streak", str(get_streak(user)) + " day(s) in a row"]]
    row_number = 0
    for row in rows:
        make_label(details, row[0], bold=True).grid(row=row_number, column=0, sticky="w", padx=(0, px(30)), pady=px(5))
        make_label(details, row[1]).grid(row=row_number, column=1, sticky="w", pady=px(5))
        row_number = row_number + 1
    make_hint(details, "The streak counts the days in a row on which you signed in or completed a task.").grid(
        row=row_number, column=0, columnspan=2, sticky="w", pady=(px(8), 0))


# ------------------------- Logout / Exit -----------------------------

# Log out and go back to the Sign In screen.
def logout():
    global current_email, current_settings
    current_email = ""
    current_settings = dict(DEFAULT_SETTINGS)
    show_login_screen()


# Save & Exit. Data is already saved after every change, so we just close.
def save_and_exit():
    messagebox.showinfo("Goodbye", "All your data is saved in the CSV files. Goodbye!")
    root.destroy()


# =====================================================================
# SECTION 7 - SCROLLING AND STARTING THE PROGRAM
# =====================================================================

# True if the page is taller than the window (only then can it scroll).
def page_can_scroll():
    box = canvas.bbox("all")
    if box is None:
        return False
    return box[3] > canvas.winfo_height()


# Scroll the page with the mouse wheel or a two-finger touchpad swipe.
#   Windows: one wheel "click" gives delta 120; a touchpad sends many small
#            deltas, so we add them up and scroll 1 step for every 40.
#   Mac:     event.delta is already a small number like 1, 2, 3.
#   Linux:   the wheel sends Button-4 (up) and Button-5 (down).
def on_mouse_wheel(event):
    global scroll_buffer
    if not page_can_scroll():
        return
    if event.num == 4:
        canvas.yview_scroll(-1, "units")
        return
    if event.num == 5:
        canvas.yview_scroll(1, "units")
        return
    if sys.platform == "darwin":
        steps = abs(event.delta)
        if steps > 5:
            steps = 5
        if steps < 1:
            steps = 1
        if event.delta > 0:
            canvas.yview_scroll(-steps, "units")
        else:
            canvas.yview_scroll(steps, "units")
        return
    scroll_buffer = scroll_buffer + event.delta
    while scroll_buffer >= 40:
        canvas.yview_scroll(-1, "units")
        scroll_buffer = scroll_buffer - 40
    while scroll_buffer <= -40:
        canvas.yview_scroll(1, "units")
        scroll_buffer = scroll_buffer + 40


# Newer Tk versions (8.7 / 9) send a special "TouchpadScroll" event for
# two-finger swipes. We add up the small movements and scroll smoothly.
def on_touchpad_scroll(event):
    global scroll_buffer
    if not page_can_scroll():
        return
    try:
        deltas = root.tk.splitlist(root.tk.call("tk::PreciseScrollDeltas", event.delta))
        movement = float(deltas[1])
    except (tk.TclError, ValueError, IndexError):
        return
    scroll_buffer = scroll_buffer + movement
    while scroll_buffer >= 10:
        canvas.yview_scroll(-1, "units")
        scroll_buffer = scroll_buffer - 10
    while scroll_buffer <= -10:
        canvas.yview_scroll(1, "units")
        scroll_buffer = scroll_buffer + 10


# Page Up / Page Down keys also scroll the page.
def on_page_up(event):
    if page_can_scroll():
        canvas.yview_scroll(-1, "pages")


def on_page_down(event):
    if page_can_scroll():
        canvas.yview_scroll(1, "pages")


# When the content changes size, update how far the page can scroll.
def on_content_resize(event):
    box = canvas.bbox("all")
    if box is None:
        return
    height = box[3]
    if height < canvas.winfo_height():
        height = canvas.winfo_height()
    canvas.configure(scrollregion=(0, 0, box[2], height))


# When the window changes size, make the content as wide as the window.
def on_window_resize(event):
    canvas.itemconfigure("content", width=event.width)
    on_content_resize(event)


# Make text sharp on high-resolution Windows laptops.
def make_text_sharp_on_windows():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


# Create the window, the sidebar and the scrollable page, then show Sign In.
def main():
    global root, sidebar, canvas, main_frame, scale
    setup_files()
    make_text_sharp_on_windows()

    root = tk.Tk()
    root.title("Smart Study Planner")
    # Work out the screen zoom: Tk uses 1.333 pixels per point on a normal screen.
    try:
        scale = float(root.tk.call("tk", "scaling")) / 1.333
    except (tk.TclError, ValueError):
        scale = 1.0
    if scale < 1:
        scale = 1.0
    root.geometry(str(px(1200)) + "x" + str(px(780)))
    root.minsize(px(980), px(620))

    # Layout of the window: sidebar | page | scrollbar
    root.columnconfigure(1, weight=1)
    root.rowconfigure(0, weight=1)
    sidebar = tk.Frame(root, width=px(220))
    sidebar.grid(row=0, column=0, sticky="ns")
    sidebar.pack_propagate(False)        # keep the sidebar at a fixed width

    canvas = tk.Canvas(root, highlightthickness=0, bd=0, yscrollincrement=px(24))
    canvas.grid(row=0, column=1, sticky="nsew")
    scrollbar = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
    scrollbar.grid(row=0, column=2, sticky="ns")
    canvas.configure(yscrollcommand=scrollbar.set)

    main_frame = tk.Frame(canvas)
    canvas.create_window((0, 0), window=main_frame, anchor="nw", tags="content")
    main_frame.bind("<Configure>", on_content_resize)
    canvas.bind("<Configure>", on_window_resize)

    # Scrolling: mouse wheel, touchpad and keyboard, anywhere in the window.
    root.bind_all("<MouseWheel>", on_mouse_wheel)
    root.bind_all("<Button-4>", on_mouse_wheel)
    root.bind_all("<Button-5>", on_mouse_wheel)
    root.bind_all("<Prior>", on_page_up)
    root.bind_all("<Next>", on_page_down)
    try:
        root.bind_all("<TouchpadScroll>", on_touchpad_scroll)   # only exists in newer Tk
    except tk.TclError:
        pass

    show_login_screen()
    root.mainloop()


# Run main() only when this file is started directly.
if __name__ == "__main__":
    main()
