from django.contrib import admin
from .models import QuestionPaper, TeacherReminder

@admin.register(QuestionPaper)
class QuestionPaperAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at")
    readonly_fields = ("created_at",)


@admin.register(TeacherReminder)
class TeacherReminderAdmin(admin.ModelAdmin):
    list_display = ("event_name", "teacher", "event_date", "event_time", "is_dismissed", "created_at")
    list_filter = ("event_date", "is_dismissed", "teacher")
    search_fields = ("event_name", "description")
    readonly_fields = ("created_at",)
