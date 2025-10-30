from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from papers.models import TeacherReminder
from django.utils import timezone

class Command(BaseCommand):
    help = 'Debug TODO/Reminder list'

    def handle(self, *args, **options):
        self.stdout.write(f"\n{'='*80}")
        self.stdout.write(f"TODO/REMINDER LIST DEBUG")
        self.stdout.write(f"{'='*80}\n")
        
        # Get all users who are teachers (not staff)
        teachers = User.objects.filter(is_staff=False)
        
        self.stdout.write(f"Total teachers (non-staff users): {teachers.count()}\n")
        
        for teacher in teachers:
            self.stdout.write(f"\n--- Teacher: {teacher.username} ({teacher.email}) ---")
            
            # Get all reminders for this teacher
            all_reminders = TeacherReminder.objects.filter(teacher=teacher)
            active_reminders = all_reminders.filter(is_dismissed=False)
            
            self.stdout.write(f"Total reminders: {all_reminders.count()}")
            self.stdout.write(f"Active (not dismissed): {active_reminders.count()}")
            self.stdout.write(f"Dismissed: {all_reminders.filter(is_dismissed=True).count()}")
            
            if active_reminders.exists():
                self.stdout.write("\nActive reminders:")
                for r in active_reminders:
                    self.stdout.write(f"  • ID:{r.id} | {r.event_name}")
                    self.stdout.write(f"    Date: {r.event_date} {r.event_time}")
                    self.stdout.write(f"    is_due: {r.is_due} | is_past: {r.is_past}")
                    
                # Categorize reminders
                due_reminders = [r for r in active_reminders if r.is_due and not r.is_past]
                upcoming_reminders = [r for r in active_reminders if not r.is_due]
                past_reminders = [r for r in active_reminders if r.is_past]
                
                self.stdout.write(f"\n  Categorization:")
                self.stdout.write(f"    Due now: {len(due_reminders)}")
                self.stdout.write(f"    Upcoming: {len(upcoming_reminders)}")
                self.stdout.write(f"    Past: {len(past_reminders)}")
            else:
                self.stdout.write("  No active reminders")
            
            self.stdout.write("-" * 80)
