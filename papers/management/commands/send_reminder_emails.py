from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from papers.models import TeacherReminder
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Send email notifications for due reminders'

    def handle(self, *args, **options):
        """
        Check for reminders that are due and send email notifications.
        This should be run periodically (e.g., every 15 minutes via cron/scheduler).
        """
        now = timezone.now()
        
        # Get all non-dismissed reminders where email hasn't been sent yet
        reminders = TeacherReminder.objects.filter(is_dismissed=False, email_sent=False)
        
        sent_count = 0
        for reminder in reminders:
            # Combine date and time
            event_datetime = datetime.combine(reminder.event_date, reminder.event_time)
            
            # Make timezone aware
            if not timezone.is_aware(event_datetime):
                event_datetime = timezone.make_aware(event_datetime)
            
            # Calculate time difference
            time_until_event = event_datetime - now
            
            # Send email if event is within 1 hour in the future (or already passed but not more than 1 hour ago)
            # This gives teachers advance notice
            if timedelta(minutes=-60) <= time_until_event <= timedelta(hours=1):
                if self.send_reminder_email(reminder):
                    # Mark email as sent
                    reminder.email_sent = True
                    reminder.save()
                    sent_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Sent email for: {reminder.event_name} to {reminder.teacher.email}')
                    )
        
        if sent_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'\n✅ Successfully sent {sent_count} reminder email(s)')
            )
        else:
            self.stdout.write(
                self.style.WARNING('ℹ️ No reminders due for email notification')
            )

    def send_reminder_email(self, reminder):
        """Send email notification for a reminder"""
        try:
            teacher = reminder.teacher
            
            # Check if teacher has email
            if not teacher.email:
                logger.warning(f'Teacher {teacher.username} has no email address')
                return False
            
            # Prepare email content
            subject = f'🔔 Reminder: {reminder.event_name}'
            
            # Build message
            message_lines = [
                f'Hello {teacher.username},',
                '',
                f'This is a reminder for your upcoming event:',
                '',
                f'📋 Event: {reminder.event_name}',
                f'📅 Date: {reminder.event_date.strftime("%B %d, %Y")}',
                f'🕐 Time: {reminder.event_time.strftime("%I:%M %p")}',
            ]
            
            # Add description if available
            if reminder.description:
                message_lines.extend([
                    '',
                    '📝 Description:',
                    reminder.description,
                ])
            
            message_lines.extend([
                '',
                '---',
                'This is an automatic reminder from Lecture AI.',
                'Login to your dashboard to manage your reminders.',
                '',
                'Best regards,',
                'Lecture AI Team'
            ])
            
            message = '\n'.join(message_lines)
            
            # Send email
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [teacher.email],
                fail_silently=False,
            )
            
            logger.info(f'Sent reminder email to {teacher.email} for event: {reminder.event_name}')
            return True
            
        except Exception as e:
            logger.error(f'Failed to send reminder email: {e}')
            self.stdout.write(
                self.style.ERROR(f'✗ Failed to send email for: {reminder.event_name} - {str(e)}')
            )
            return False
