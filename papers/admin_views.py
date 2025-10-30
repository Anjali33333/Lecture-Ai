from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from .models import QuestionPaper, TeacherReminder
from django.http import JsonResponse, HttpResponse
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from django.db.models import Count
from django.contrib import messages
from datetime import datetime

@login_required
def admin_dashboard(request):
    # Show only admin-specific content for staff users
    if request.user.is_staff:
        users = User.objects.all().order_by('-date_joined')
        total_users = users.count()
        total_papers = QuestionPaper.objects.count()
        # Get all papers with user information
        all_papers = QuestionPaper.objects.select_related('user').order_by('-created_at')
    else:
        # Regular teachers see their own dashboard with reminders
        users = []
        total_users = 0
        total_papers = 0
        all_papers = []
        
        # Get reminders for regular teachers
        reminders = TeacherReminder.objects.filter(teacher=request.user, is_dismissed=False)
        due_reminders = [r for r in reminders if r.is_due and not r.is_past]
        upcoming_reminders = [r for r in reminders if not r.is_due]
        past_reminders = [r for r in reminders if r.is_past]
        
        context = {
            'users': users,
            'total_users': total_users,
            'total_papers': total_papers,
            'all_papers': all_papers,
            'due_reminders': due_reminders,
            'upcoming_reminders': upcoming_reminders,
            'past_reminders': past_reminders,
        }
        return render(request, 'papers/admin_dashboard.html', context)
    
    # Admin users don't see reminders
    context = {
        'users': users,
        'total_users': total_users,
        'total_papers': total_papers,
        'all_papers': all_papers,
        'due_reminders': [],
        'upcoming_reminders': [],
        'past_reminders': [],
    }
    return render(request, 'papers/admin_dashboard.html', context)

@staff_member_required
def admin_user_papers(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    papers = QuestionPaper.objects.filter(user=user).order_by('-created_at')
    return render(request, 'papers/admin_user_papers.html', {'user': user, 'papers': papers})

@staff_member_required
def toggle_ban_user(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    profile = getattr(user, 'profile', None)
    if profile:
        profile.banned = not profile.banned
        profile.save()
        
        # Add success message
        if profile.banned:
            messages.success(request, f'User "{user.username}" has been banned. They will be logged out automatically.')
        else:
            messages.success(request, f'User "{user.username}" has been unbanned. They can now login again.')
    
    return redirect('admin_dashboard')

@staff_member_required
def admin_report(request):
    # simple analytics
    users_by_count = QuestionPaper.objects.values('user__username').annotate(count=Count('id')).order_by('-count')[:20]
    total_users = User.objects.count()
    total_papers = QuestionPaper.objects.count()
    context = {
        'users_by_count': users_by_count,
        'total_users': total_users,
        'total_papers': total_papers,
    }
    return render(request, 'papers/admin_report.html', context)

@staff_member_required
def admin_report_pdf(request):
    # generate a simple PDF analytics report
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50
    p.setFont('Helvetica-Bold', 16)
    p.drawCentredString(width/2, y, 'Site Analytics Report')
    y -= 30
    p.setFont('Helvetica', 12)
    total_users = User.objects.count()
    total_papers = QuestionPaper.objects.count()
    p.drawString(60, y, f'Total users: {total_users}')
    y -= 18
    p.drawString(60, y, f'Total papers: {total_papers}')
    y -= 24
    p.setFont('Helvetica-Bold', 12)
    p.drawString(60, y, 'Top users by papers generated:')
    y -= 18
    users_by_count = QuestionPaper.objects.values('user__username').annotate(count=Count('id')).order_by('-count')[:50]
    p.setFont('Helvetica', 11)
    for u in users_by_count:
        p.drawString(80, y, f"{u['user__username']}: {u['count']}")
        y -= 14
        if y < 72:
            p.showPage()
            y = height - 50
    p.showPage()
    p.save()
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="site_report.pdf"'
    return response


@login_required
def add_reminder(request):
    if request.method == 'POST':
        event_name = request.POST.get('event_name')
        event_date = request.POST.get('event_date')
        event_time = request.POST.get('event_time')
        description = request.POST.get('description', '')
        
        if event_name and event_date and event_time:
            try:
                TeacherReminder.objects.create(
                    teacher=request.user,
                    event_name=event_name,
                    event_date=event_date,
                    event_time=event_time,
                    description=description
                )
                messages.success(request, 'Reminder added successfully!')
            except Exception as e:
                messages.error(request, f'Error adding reminder: {str(e)}')
        else:
            messages.error(request, 'Please fill in all required fields.')
    
    # Redirect to home page instead of admin dashboard
    return redirect('home')


@login_required
def delete_reminder(request, reminder_id):
    try:
        reminder = TeacherReminder.objects.get(pk=reminder_id, teacher=request.user)
        reminder.delete()
        messages.success(request, 'Reminder deleted successfully!')
    except TeacherReminder.DoesNotExist:
        messages.info(request, 'This reminder has already been removed or expired.')
    
    # Redirect to home page instead of admin dashboard
    return redirect('home')


@login_required
def dismiss_reminder(request, reminder_id):
    try:
        reminder = TeacherReminder.objects.get(pk=reminder_id, teacher=request.user)
        reminder.is_dismissed = True
        reminder.save()
        return JsonResponse({'status': 'success'})
    except TeacherReminder.DoesNotExist:
        return JsonResponse({'status': 'already_removed', 'message': 'Reminder already removed or expired'})


@login_required
def test_todo(request):
    """Debug view for TODO list"""
    reminders = TeacherReminder.objects.filter(teacher=request.user, is_dismissed=False)
    due_reminders = [r for r in reminders if r.is_due and not r.is_past]
    upcoming_reminders = [r for r in reminders if not r.is_due]
    past_reminders = [r for r in reminders if r.is_past]
    
    context = {
        'total_reminders': reminders.count(),
        'due_reminders': due_reminders,
        'upcoming_reminders': upcoming_reminders,
        'past_reminders': past_reminders,
        'due_count': len(due_reminders),
        'upcoming_count': len(upcoming_reminders),
        'past_count': len(past_reminders),
    }
    return render(request, 'papers/test_todo.html', context)
