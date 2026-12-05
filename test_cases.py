# =====================================================================
#  test_cases.py  -  the 5 tests from our project report
#  Run with:   python test_cases.py
#  (keep this file in the same folder as smart_study_planner.py)
#  The tests use a separate "test_data" folder, so your real data is safe.
# =====================================================================

import os
from datetime import date, timedelta

import smart_study_planner as planner

# Use a separate folder for test data.
TEST_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_data")
planner.DATA_FOLDER = TEST_FOLDER


# Delete the test files so every run starts fresh.
def clean_test_folder():
    for name in ["users.csv", "tasks.csv", "settings.csv", "exams.csv"]:
        path = os.path.join(TEST_FOLDER, name)
        if os.path.exists(path):
            os.remove(path)
    if os.path.exists(TEST_FOLDER):
        os.rmdir(TEST_FOLDER)


# Test 1 (Normal): valid login with correct Gmail and password.
def test_valid_login():
    error = planner.register_user("Test Student", "test.student@gmail.com", "9876543210", "1", "secret123")
    assert error == "", error
    assert planner.check_login("test.student@gmail.com", "secret123") is True
    assert planner.check_login("test.student@gmail.com", "wrongpass") is False
    assert planner.find_user("test.student@gmail.com")["password_hash"] != "secret123"
    print("Test 1 PASSED: valid login works, wrong password rejected, password stored as a hash.")


# Test 2 (Normal): Math, weight 8, deadline 2 days, hours 3.
def test_priority_score():
    error, task = planner.validate_task("Math", "8", "2", "3")     # "2" = 2 days from today
    assert error == "", error
    days_left = planner.days_until(task["deadline"])
    score = planner.calculate_priority(int(task["weight"]), days_left, float(task["hours"]))
    print("Test 2: S = (8 x 0.4) + ((10 - 2) x 0.4) + (3 x 0.2) =", score)
    assert days_left == 2
    assert score == 7.0
    print("Test 2 PASSED: priority score is 7.0")


# Test 3 (Special): 9.5 hours in one day must trigger the burnout warning.
def test_burnout():
    assert planner.is_overloaded(9.5) is True
    assert planner.is_overloaded(8) is False
    today = date.today().isoformat()
    tasks = [
        {"id": "1", "email": "x", "subject": "Physics", "weight": "7", "deadline": today, "hours": "5", "status": "pending"},
        {"id": "2", "email": "x", "subject": "Chemistry", "weight": "6", "deadline": today, "hours": "4.5", "status": "pending"},
    ]
    plan, unplanned, used = planner.generate_plan(planner.get_sorted_pending(tasks), 10)
    assert used == 9.5
    assert planner.is_overloaded(used) is True
    print("Test 3 PASSED: 9.5 hours triggers 'Burnout warning: over 8 hours, please reschedule'.")


# Test 4 (Invalid): registering with 'user.com' must be rejected.
def test_invalid_email():
    assert planner.is_valid_gmail("user.com") is False
    error = planner.register_user("Bad Email", "user.com", "9876543210", "1", "secret123")
    assert error == "Invalid Gmail format"
    print("Test 4 PASSED: 'user.com' rejected with message:", error)


# Test 5 (Boundary): deadline = 0 days (due today) works without any error.
def test_deadline_today():
    error, task = planner.validate_task("English", "5", "0", "2")   # "0" = today
    assert error == "", error
    days_left = planner.days_until(task["deadline"])
    score = planner.calculate_priority(5, days_left, 2)
    assert days_left == 0
    assert score == 6.4          # urgency part is the maximum: (10 - 0) x 0.4 = 4.0
    assert planner.calculate_readiness(50, 0) == 50.0
    print("Test 5 PASSED: deadline today handled, score =", score, "(maximum urgency, no division by zero).")


# Run all 5 tests.
def run_all_tests():
    clean_test_folder()
    os.makedirs(TEST_FOLDER, exist_ok=True)
    planner.setup_files()
    test_valid_login()
    test_priority_score()
    test_burnout()
    test_invalid_email()
    test_deadline_today()
    clean_test_folder()
    print("\nAll 5 tests passed!")


if __name__ == "__main__":
    run_all_tests()
