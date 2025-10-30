from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

class Command(BaseCommand):
    help = 'Show current time and suggest test reminder time'

    def handle(self, *args, **options):
        now = timezone.now()
        local_now = timezone.localtime(now)
        test_time = local_now + timedelta(minutes=30)
        
        self.stdout.write(f"\n{'='*80}")
        self.stdout.write(f"UTC Time: {now}")
        self.stdout.write(f"Local Time: {local_now}")
        self.stdout.write(f"{'='*80}\n")
        
        self.stdout.write(self.style.SUCCESS(f"\n📅 To test email reminders, create a reminder with:"))
        self.stdout.write(f"   Date: {test_time.strftime('%Y-%m-%d')}")
        self.stdout.write(f"   Time: {test_time.strftime('%H:%M:%S')}")
        self.stdout.write(f"\n   This is 30 minutes from now and will trigger an email!")
        self.stdout.write(f"{'='*80}\n")
