from django.core.management.base import BaseCommand
from papers.models import TeacherReminder
from django.utils import timezone
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Check all reminders and their status'

    def handle(self, *args, **options):
        reminders = TeacherReminder.objects.all()
        now = timezone.now()
        
        self.stdout.write(f"\n{'='*80}")
        self.stdout.write(f"Current time: {now}")
        self.stdout.write(f"Total reminders: {reminders.count()}")
        self.stdout.write(f"{'='*80}\n")
        
        for r in reminders:
            self.stdout.write(f"\n--- Reminder ID: {r.id} ---")
            self.stdout.write(f"Event Name: {r.event_name}")
            self.stdout.write(f"Event Date: {r.event_date}")
            self.stdout.write(f"Event Time: {r.event_time}")
            self.stdout.write(f"Teacher: {r.teacher.email if r.teacher else 'None'}")
            self.stdout.write(f"Is Dismissed: {r.is_dismissed}")
            self.stdout.write(f"Email Sent: {r.email_sent}")
            self.stdout.write(f"is_due (for popup): {r.is_due}")
            self.stdout.write(f"is_past: {r.is_past}")
            
            # Debug time calculations
            event_datetime = datetime.combine(r.event_date, r.event_time)
            if not timezone.is_aware(event_datetime):
                event_datetime = timezone.make_aware(event_datetime)
                
            time_diff = event_datetime - now
            minutes_until = time_diff.total_seconds() / 60
            
            self.stdout.write(f"Event DateTime (combined): {event_datetime}")
            self.stdout.write(f"Time until event: {time_diff}")
            self.stdout.write(f"Minutes until event: {minutes_until:.2f}")
            
            # Check email sending criteria
            email_window_start = timedelta(minutes=-60)
            email_window_end = timedelta(hours=1)  # 1 hour before event
            should_send_email = email_window_start <= time_diff <= email_window_end
            
            self.stdout.write(f"Should send email (within -60min to +1hour): {should_send_email}")
            if should_send_email and not r.email_sent and not r.is_dismissed:
                self.stdout.write(self.style.SUCCESS("⚠️ THIS REMINDER SHOULD GET AN EMAIL!"))
            
            self.stdout.write("-" * 80)

