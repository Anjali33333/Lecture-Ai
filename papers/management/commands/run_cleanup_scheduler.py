from django.core.management.base import BaseCommand
from django.core.management import call_command
import time
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Continuously run cleanup of expired reminders'

    def add_arguments(self, parser):
        parser.add_argument(
            '--interval',
            type=int,
            default=300,  # 5 minutes
            help='Interval in seconds between cleanup runs (default: 300)'
        )

    def handle(self, *args, **options):
        interval = options['interval']
        
        self.stdout.write(
            self.style.SUCCESS(f'🔄 Starting expired reminder cleanup scheduler (checking every {interval} seconds)')
        )
        
        try:
            while True:
                self.stdout.write(f'\n⏰ Running cleanup check at {time.strftime("%Y-%m-%d %H:%M:%S")}')
                
                try:
                    call_command('delete_expired_reminders')
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'❌ Error during cleanup: {str(e)}')
                    )
                    logger.error(f'Cleanup error: {e}', exc_info=True)
                
                self.stdout.write(f'⏸️ Waiting {interval} seconds until next check...\n')
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING('\n⚠️ Cleanup scheduler stopped by user')
            )
