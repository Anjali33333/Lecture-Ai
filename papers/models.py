
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


class QuestionPaper(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='question_papers')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"QuestionPaper #{self.pk} ({self.created_at:%Y-%m-%d %H:%M})"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    banned = models.BooleanField(default=False)
    full_name = models.CharField(max_length=200, blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"Profile for {self.user.username}"
    
    @property
    def display_name(self):
        """Return full name if available, otherwise username"""
        return self.full_name if self.full_name else self.user.username


class TeacherReminder(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reminders')
    event_name = models.CharField(max_length=200)
    event_date = models.DateField()
    event_time = models.TimeField()
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_dismissed = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)  # Track if email notification was sent

    class Meta:
        ordering = ['event_date', 'event_time']

    def __str__(self):
        return f"{self.event_name} - {self.event_date} {self.event_time}"

    @property
    def is_due(self):
        """Check if the reminder is due (event time has passed or is within 1 hour)"""
        from datetime import datetime, timedelta
        
        # Combine date and time
        event_datetime = datetime.combine(self.event_date, self.event_time)
        
        # Make timezone aware if needed
        if not timezone.is_aware(event_datetime):
            event_datetime = timezone.make_aware(event_datetime)
        
        # Get current time
        now = timezone.now()
        
        # Show reminder if event is within 1 hour or has passed but not more than 24 hours ago
        time_until_event = event_datetime - now
        time_since_event = now - event_datetime
        
        # Show if event is within next hour OR if event passed within last 24 hours
        return (time_until_event <= timedelta(hours=1) and time_until_event >= timedelta(0)) or \
               (time_since_event >= timedelta(0) and time_since_event <= timedelta(hours=24))

    @property
    def is_past(self):
        """Check if the event has already passed by more than 24 hours"""
        from datetime import datetime, timedelta
        
        # Combine date and time
        event_datetime = datetime.combine(self.event_date, self.event_time)
        
        # Make timezone aware if needed
        if not timezone.is_aware(event_datetime):
            event_datetime = timezone.make_aware(event_datetime)
        
        # Get current time
        now = timezone.now()
        
        # Past if event was more than 24 hours ago
        return (now - event_datetime) > timedelta(hours=24)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
