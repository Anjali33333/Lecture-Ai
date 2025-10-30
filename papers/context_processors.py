def user_context(request):
    context = {'user': request.user}
    
    # Add reminder count and due reminders for all authenticated users (teachers)
    if request.user.is_authenticated and not request.user.is_staff:
        from .models import TeacherReminder
        reminders = TeacherReminder.objects.filter(teacher=request.user, is_dismissed=False)
        due_reminders = [r for r in reminders if r.is_due and not r.is_past]
        context['due_reminders_count'] = len(due_reminders)
        context['due_reminders'] = due_reminders
    else:
        context['due_reminders_count'] = 0
        context['due_reminders'] = []
    
    return context