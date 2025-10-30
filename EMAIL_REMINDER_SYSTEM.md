# 📧 Reminder Email Notification System

## ✅ What Was Implemented

### 1. **Automatic Email Notifications**
When a teacher sets a reminder, they will receive an email notification at the proper time with:
- 📋 Event Name
- 📅 Event Date
- 🕐 Event Time
- 📝 Description (if provided)

### 2. **Smart Email Sending**
- Emails are sent **15 minutes before** the event time
- Emails can also be sent **up to 1 hour after** if the event just passed
- Each reminder email is sent **only once** (tracked by `email_sent` field)
- No duplicate emails

### 3. **Two Ways to Run**

#### Option A: Manual Check (Run Once)
```bash
cd qpaper_project
python manage.py send_reminder_emails
```

#### Option B: Automatic Scheduler (Runs Continuously)
```bash
cd qpaper_project
python manage.py run_reminder_scheduler
```
- Checks every 5 minutes automatically
- Keeps running in the background
- Press Ctrl+C to stop

## 🚀 How To Use

### Setup (One Time Only)

1. **Email Already Configured** ✅
   Your `.env` file already has:
   ```
   EMAIL_HOST_USER=anjalisreekumar0304@gmail.com
   EMAIL_HOST_PASSWORD=zcoh ldjn esfp xcpx
   ```

2. **Database Migration Applied** ✅
   ```bash
   python manage.py migrate
   ```

### Start the Email Scheduler

**Option 1: Run in Separate Terminal (Recommended)**
1. Open a **new terminal/command prompt**
2. Navigate to project folder:
   ```bash
   cd "c:\Users\TUF\OneDrive\Desktop\Hope (3)\Hope\Hope\qpaper_project"
   ```
3. Start the scheduler:
   ```bash
   python manage.py run_reminder_scheduler
   ```
4. Keep this terminal open (it will check for reminders every 5 minutes)

**Option 2: Change Check Interval**
```bash
# Check every 1 minute (for testing)
python manage.py run_reminder_scheduler --interval 1

# Check every 10 minutes
python manage.py run_reminder_scheduler --interval 10
```

## 📝 How It Works

### Teacher Workflow:
1. Teacher logs in to dashboard
2. Teacher creates a reminder:
   - Event Name: "Faculty Meeting"
   - Date: October 26, 2025
   - Time: 3:00 PM
   - Description: "Discuss semester curriculum"
3. Teacher saves the reminder

### System Workflow:
1. **Scheduler runs** (every 5 minutes)
2. **Checks all reminders** that:
   - Are NOT dismissed
   - Email NOT sent yet
   - Event time is within 15 minutes
3. **Sends email** to teacher's registered email
4. **Marks email as sent** (prevents duplicates)
5. Teacher receives email notification

### Email Content Example:
```
Subject: 🔔 Reminder: Faculty Meeting

Hello Anjali,

This is a reminder for your upcoming event:

📋 Event: Faculty Meeting
📅 Date: October 26, 2025
🕐 Time: 03:00 PM

📝 Description:
Discuss semester curriculum

---
This is an automatic reminder from Lecture AI.
Login to your dashboard to manage your reminders.

Best regards,
Lecture AI Team
```

## 🧪 Testing

### Test Email Immediately:

1. **Create a test reminder** (via dashboard or shell):
   ```bash
   python manage.py shell
   ```
   ```python
   from papers.models import TeacherReminder
   from django.contrib.auth.models import User
   from datetime import datetime, timedelta
   from django.utils import timezone
   
   # Get teacher user
   user = User.objects.filter(is_staff=False).first()
   
   # Create reminder for 10 minutes from now
   now = timezone.now()
   event_time = now + timedelta(minutes=10)
   
   reminder = TeacherReminder.objects.create(
       teacher=user,
       event_name='Test Email Notification',
       event_date=event_time.date(),
       event_time=event_time.time(),
       description='Testing email reminder system'
   )
   
   print(f'Created reminder for {user.email}')
   exit()
   ```

2. **Manually trigger email send**:
   ```bash
   python manage.py send_reminder_emails
   ```

3. **Check teacher's email inbox** for the notification

### Test Scheduler:

1. **Start scheduler with 1-minute interval**:
   ```bash
   python manage.py run_reminder_scheduler --interval 1
   ```

2. **Create reminder** (10 minutes in future)

3. **Wait 10 minutes**

4. **Scheduler will detect and send email automatically**

5. **Check console output** for confirmation

## 📊 Database Fields

**TeacherReminder Model:**
```python
teacher           # User who created the reminder
event_name        # Name of the event
event_date        # Date of the event
event_time        # Time of the event
description       # Optional description
is_dismissed      # If teacher dismissed the popup
email_sent        # NEW: Tracks if email was sent
created_at        # When reminder was created
```

## 🔧 Management Commands

### 1. `send_reminder_emails`
**Purpose:** Check and send emails for due reminders (run once)

**Usage:**
```bash
python manage.py send_reminder_emails
```

**Output:**
```
✓ Sent email for: Faculty Meeting to teacher@gmail.com
✅ Successfully sent 1 reminder email(s)
```

### 2. `run_reminder_scheduler`
**Purpose:** Continuously check and send emails (runs forever)

**Usage:**
```bash
python manage.py run_reminder_scheduler [--interval MINUTES]
```

**Options:**
- `--interval`: Check interval in minutes (default: 5)

**Output:**
```
🚀 Starting reminder email scheduler (checking every 5 minutes)
Press Ctrl+C to stop

⏰ Checking for due reminders...
✓ Sent email for: Faculty Meeting to teacher@gmail.com
✅ Successfully sent 1 reminder email(s)
💤 Sleeping for 5 minutes...
```

## ⚙️ Configuration

### Email Timing
Edit `send_reminder_emails.py` to change when emails are sent:

```python
# Current: Send 15 minutes before event
if timedelta(minutes=-60) <= time_until_event <= timedelta(minutes=15):

# Change to 30 minutes before:
if timedelta(minutes=-60) <= time_until_event <= timedelta(minutes=30):

# Change to 1 hour before:
if timedelta(minutes=-60) <= time_until_event <= timedelta(minutes=60):
```

### Email Content
Edit `send_reminder_emails.py` → `send_reminder_email()` function to customize:
- Subject line
- Message content
- Formatting

## 🚨 Important Notes

1. **Email Credentials Required**
   - Must have valid Gmail credentials in `.env`
   - Gmail App Password must be enabled
   - See `EMAIL_SETUP_INSTRUCTIONS.md` for setup

2. **Scheduler Must Be Running**
   - For automatic emails, scheduler must be running
   - Run in separate terminal window
   - Or use a process manager (PM2, systemd, etc.)

3. **Teacher Must Have Email**
   - Teacher account must have email address set
   - Check in Django admin or database

4. **No Duplicate Emails**
   - `email_sent` field prevents duplicates
   - Once email is sent, it won't send again
   - Even if scheduler runs multiple times

## 🎯 Production Deployment

### Option 1: Windows Task Scheduler
1. Create batch file `run_scheduler.bat`:
   ```batch
   cd C:\path\to\qpaper_project
   python manage.py run_reminder_scheduler
   ```
2. Add to Task Scheduler to run at startup

### Option 2: Linux Cron (if deploying to Linux)
```bash
# Add to crontab
*/5 * * * * cd /path/to/project && python manage.py send_reminder_emails
```

### Option 3: Supervisor (Recommended for Linux)
```ini
[program:reminder_scheduler]
command=/path/to/python manage.py run_reminder_scheduler
directory=/path/to/qpaper_project
autostart=true
autorestart=true
```

## ✅ Summary

**What's Working:**
- ✓ Email notifications for reminders
- ✓ Automatic email sending based on time
- ✓ No duplicate emails
- ✓ Proper email formatting
- ✓ Optional description support
- ✓ Background scheduler
- ✓ Manual testing command

**To Start Using:**
1. Open new terminal
2. Run: `python manage.py run_reminder_scheduler`
3. Create reminders in teacher dashboard
4. Emails will be sent automatically!

**Files Created/Modified:**
1. `papers/models.py` - Added `email_sent` field
2. `papers/management/commands/send_reminder_emails.py` - Email sending logic
3. `papers/management/commands/run_reminder_scheduler.py` - Background scheduler
4. `papers/migrations/0006_teacherreminder_email_sent.py` - Database migration

🎉 **Email notification system is ready to use!**
