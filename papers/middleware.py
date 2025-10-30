from django.shortcuts import redirect
from django.contrib.auth import logout
from django.contrib import messages
from django.urls import reverse


class BannedUserMiddleware:
    """
    Middleware to check if a logged-in user is banned.
    If banned, log them out and redirect to login page.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only check for authenticated users
        if request.user.is_authenticated:
            # Skip check for staff/admin users
            if not request.user.is_staff:
                try:
                    # Check if user has a profile and is banned
                    if hasattr(request.user, 'profile') and request.user.profile.banned:
                        # Log the user out
                        logout(request)
                        # Add error message
                        messages.error(request, 'Your account has been banned. Please contact the administrator.')
                        # Redirect to login page
                        return redirect('login')
                except Exception:
                    # If there's any error checking the profile, continue normally
                    pass
        
        response = self.get_response(request)
        return response
