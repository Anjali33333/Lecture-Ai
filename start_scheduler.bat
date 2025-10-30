@echo off
echo ========================================
echo   Reminder Email Scheduler
echo ========================================
echo.
echo This will check for due reminders every 5 minutes
echo and send email notifications automatically.
echo.
echo Press Ctrl+C to stop the scheduler
echo.
pause

cd "C:\Users\TUF\OneDrive\Desktop\Hope (3)\Hope\Hope\qpaper_project"
python manage.py run_reminder_scheduler --interval 300
