
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.urls import reverse
import random
import string
def logout_view(request):
    logout(request)
    return redirect('login')

def register(request):
    if request.method == 'POST':
        # Verify "I'm not a robot" checkbox
        not_robot = request.POST.get('not_robot')
        if not not_robot:
            messages.error(request, 'Please verify that you are not a robot.')
            return render(request, 'papers/register.html')
        
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        if not username or not email or not password or not confirm_password:
            messages.error(request, 'All fields are required.')
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            login(request, user)
            return redirect('home')
    return render(request, 'papers/register.html')

def login_view(request):
    if request.method == 'POST':
        # Verify "I'm not a robot" checkbox
        not_robot = request.POST.get('not_robot')
        if not not_robot:
            messages.error(request, 'Please verify that you are not a robot.')
            return render(request, 'papers/login.html')
        
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = User.objects.filter(email=email).first()
        if user:
            # Check if user is banned before authentication
            try:
                if hasattr(user, 'profile') and user.profile.banned:
                    messages.error(request, 'Your account has been banned. Please contact the administrator.')
                    return render(request, 'papers/login.html')
            except Exception:
                # If profile doesn't exist, continue with normal login
                pass
            
            user = authenticate(request, username=user.username, password=password)
            if user:
                login(request, user)
                # If the user is staff, redirect to admin dashboard
                if user.is_staff:
                    return redirect('admin_dashboard')
                return redirect('home')
        messages.error(request, 'Invalid email or password.')
    return render(request, 'papers/login.html')


def generate_temporary_password(length=10):
    """Generate a random temporary password"""
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(random.choice(characters) for i in range(length))


def forgot_password(request):
    """Handle forgot password requests - send reset link"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        
        if not email:
            messages.error(request, 'Please enter your email address.')
            return render(request, 'papers/forgot_password.html')
        
        # Check if user exists with this email
        try:
            user = User.objects.get(email=email)
            
            # Generate password reset token
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Build reset link
            reset_link = request.build_absolute_uri(
                reverse('password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
            )
            
            # Send email with reset link
            subject = 'Password Reset - Lecture AI'
            message = f"""
Hello {user.username},

You requested a password reset for your Lecture AI account.

Click the link below to reset your password:
{reset_link}

This link will expire in 24 hours.

If you did not request this password reset, please ignore this email.

Best regards,
Lecture AI Team
            """
            
            try:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=False,
                )
                messages.success(request, f'A password reset link has been sent to {email}. Please check your inbox.')
                return redirect('login')
            except Exception as e:
                messages.error(request, f'Failed to send email. Please try again later or contact support.')
                print(f"Email sending error: {e}")
                
        except User.DoesNotExist:
            # For security, don't reveal if email exists or not
            messages.success(request, f'If an account exists with this email, you will receive a password reset link shortly.')
            return redirect('login')
    
    return render(request, 'papers/forgot_password.html')


def password_reset_confirm(request, uidb64, token):
    """Handle password reset confirmation"""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    
    # Check if token is valid
    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            new_password = request.POST.get('new_password', '')
            confirm_password = request.POST.get('confirm_password', '')
            
            if not new_password or not confirm_password:
                messages.error(request, 'Both password fields are required.')
            elif new_password != confirm_password:
                messages.error(request, 'Passwords do not match.')
            elif len(new_password) < 6:
                messages.error(request, 'Password must be at least 6 characters long.')
            else:
                # Set new password
                user.set_password(new_password)
                user.save()
                messages.success(request, 'Your password has been reset successfully! You can now login with your new password.')
                return redirect('login')
        
        # Render password reset form
        return render(request, 'papers/password_reset_confirm.html', {
            'uidb64': uidb64,
            'token': token,
            'user': user
        })
    else:
        messages.error(request, 'This password reset link is invalid or has expired. Please request a new one.')
        return redirect('forgot_password')
