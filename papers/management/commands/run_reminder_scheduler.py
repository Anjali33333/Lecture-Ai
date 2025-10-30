from django.core.management.base import BaseCommand
from django.core.management import call_command
import time
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run reminder email scheduler in the background'

    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=5,
            help='Check interval in minutes (default: 5)'
        )

    def handle(self, *args, **options):
        interval = options['interval']
        self.stdout.write(
            self.style.SUCCESS(f'🚀 Starting reminder email scheduler (checking every {interval} minutes)')
        )
        self.stdout.write(
            self.style.WARNING('Press Ctrl+C to stop')
        )
        
        try:
            while True:
                self.stdout.write(
                    self.style.HTTP_INFO(f'\n⏰ Checking for due reminders...')
                )
                
                # Call the send_reminder_emails command
                call_command('send_reminder_emails')
                
                # Wait for the specified interval
                self.stdout.write(
                    self.style.WARNING(f'💤 Sleeping for {interval} minutes...\n')
                )
                time.sleep(interval * 60)  # Convert minutes to seconds
                
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.SUCCESS('\n\n✋ Scheduler stopped by user')
            )
