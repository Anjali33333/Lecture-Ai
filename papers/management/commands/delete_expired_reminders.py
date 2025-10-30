from django.core.management.base import BaseCommand
from django.utils import timezone
from papers.models import TeacherReminder
from datetime import datetime

class Command(BaseCommand):
    help = 'Delete expired reminders automatically'

    def handle(self, *args, **options):
        now = timezone.now()
        deleted_count = 0
        
        # Get all reminders
        all_reminders = TeacherReminder.objects.all()
        
        for reminder in all_reminders:
            # Combine date and time
            event_datetime = datetime.combine(reminder.event_date, reminder.event_time)
            
            # Make timezone aware
            if not timezone.is_aware(event_datetime):
                event_datetime = timezone.make_aware(event_datetime)
            
            # If event time has passed, delete the reminder
            if event_datetime < now:
                self.stdout.write(f'Deleting expired reminder: {reminder.event_name} (expired at {event_datetime})')
                reminder.delete()
                deleted_count += 1
        
        if deleted_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'✅ Deleted {deleted_count} expired reminder(s)')
            )
        else:
            self.stdout.write(
                self.style.WARNING('ℹ️ No expired reminders to delete')
            )
