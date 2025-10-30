from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import UserProfile, QuestionPaper
from django.core.files.storage import default_storage


@login_required
def profile_view(request):
    """Display user profile with papers"""
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    papers = QuestionPaper.objects.filter(user=request.user).order_by('-created_at')
    
    context = {
        'profile': profile,
        'papers': papers,
        'total_papers': papers.count(),
    }
    return render(request, 'papers/profile.html', context)


@login_required
def edit_profile(request):
    """Edit user profile"""
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Update full name
        full_name = request.POST.get('full_name', '').strip()
        if full_name:
            profile.full_name = full_name
        
        # Update bio
        bio = request.POST.get('bio', '').strip()
        profile.bio = bio
        
        # Handle profile picture upload
        if 'profile_picture' in request.FILES:
            # Delete old profile picture if exists
            if profile.profile_picture:
                try:
                    default_storage.delete(profile.profile_picture.path)
                except:
                    pass
            
            profile.profile_picture = request.FILES['profile_picture']
        
        profile.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile_view')
    
    return redirect('profile_view')


@login_required
def delete_profile_picture(request):
    """Delete user's profile picture"""
    profile = UserProfile.objects.get(user=request.user)
    
    if profile.profile_picture:
        try:
            default_storage.delete(profile.profile_picture.path)
        except:
            pass
        profile.profile_picture = None
        profile.save()
        messages.success(request, 'Profile picture deleted successfully!')
    
    return redirect('profile_view')
