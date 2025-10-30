@echo off
echo ========================================
echo   Expired Reminder Cleanup Scheduler
echo ========================================
echo.
echo This will automatically delete expired reminders
echo every 5 minutes in the background.
echo.
echo Press Ctrl+C to stop the scheduler
echo.
pause

cd "C:\Users\TUF\OneDrive\Desktop\Hope (3)\Hope\Hope\qpaper_project"
python manage.py run_cleanup_scheduler --interval 300
