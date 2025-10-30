# Email Setup Instructions for Forgot Password Feature

## Overview
The Forgot Password feature sends a temporary password to the user's registered email address using Gmail's SMTP service.

## Gmail Setup Steps

### 1. Enable 2-Factor Authentication (2FA)
1. Go to your Google Account: https://myaccount.google.com/
2. Navigate to **Security**
3. Under "Signing in to Google", click on **2-Step Verification**
4. Follow the steps to enable 2FA

### 2. Create an App Password
1. After enabling 2FA, go to: https://myaccount.google.com/apppasswords
2. Select **App**: Choose "Mail"
3. Select **Device**: Choose "Other (Custom name)" and enter "Lecture AI"
4. Click **Generate**
5. Google will display a 16-character password (e.g., "xxxx xxxx xxxx xxxx")
6. **IMPORTANT**: Copy this password immediately - you won't be able to see it again!

### 3. Update Your .env File
Open the `.env` file in your `qpaper_project` folder and update these lines:

```
EMAIL_HOST_USER=your-actual-email@gmail.com
EMAIL_HOST_PASSWORD=your-16-character-app-password
```

**Example:**
```
EMAIL_HOST_USER=teacher@gmail.com
EMAIL_HOST_PASSWORD=abcd efgh ijkl mnop
```

**Note**: Remove the spaces from the app password or keep them - both work with Gmail.

## Testing the Feature

### 1. Restart Your Django Server
After updating the .env file, restart your server:
```
cd qpaper_project
python manage.py runserver
```

### 2. Test Forgot Password
1. Go to: http://127.0.0.1:8000/login/
2. Click on "Forgot Password?" link
3. Enter a registered email address
4. Click "Send Temporary Password"
5. Check the email inbox for the temporary password
6. Login with the temporary password
7. **Important**: Change the password immediately from profile settings

## How It Works

1. **User Requests Reset**: User enters their registered email on the forgot password page
2. **Password Generation**: System generates a secure random 10-character password
3. **Database Update**: User's password is updated in the database
4. **Email Sent**: Temporary password is sent to user's email
5. **User Login**: User logs in with temporary password
6. **Security**: User should change password immediately after login

## Troubleshooting

### Email Not Sending
**Problem**: "SMTPAuthenticationError" or "535 Authentication failed"
- **Solution**: Make sure you're using an App Password, not your regular Gmail password
- **Check**: 2FA must be enabled on your Google account

### Connection Timeout
**Problem**: Email sending times out
- **Solution**: Check your firewall settings - port 587 must be open
- **Alternative**: Try using port 465 with SSL instead of TLS (update settings.py)

### Wrong Credentials
**Problem**: "Username and Password not accepted"
- **Solution**: Double-check your EMAIL_HOST_USER (full email) and EMAIL_HOST_PASSWORD (app password)
- **Verify**: No extra spaces or quotes in the .env file

### Email Goes to Spam
**Problem**: Temporary password email goes to spam folder
- **Solution**: This is normal for first-time sends. Ask users to check spam folder
- **Long-term**: Consider using a professional email service like SendGrid or Amazon SES

## Security Best Practices

1. **Never Commit .env File**: The `.env` file contains sensitive credentials - it's already in `.gitignore`
2. **Use App Passwords**: Never use your main Gmail password in applications
3. **Temporary Passwords**: Encourage users to change temporary passwords immediately
4. **Email Validation**: System doesn't reveal if email exists (prevents email enumeration)
5. **Rate Limiting**: Consider adding rate limiting to prevent abuse (future enhancement)

## Alternative Email Services

If you don't want to use Gmail, you can use these alternatives:

### SendGrid (Recommended for Production)
- Free tier: 100 emails/day
- More reliable than Gmail
- Better for production apps

### Mailgun
- Free tier: First 5,000 emails free
- Good for transactional emails

### Amazon SES
- Very cheap: $0.10 per 1,000 emails
- Requires AWS account

## File Changes Made

1. **qpaper_project/settings.py**: Added email configuration
2. **qpaper_project/.env**: Added email credentials placeholders
3. **papers/views_auth.py**: Added forgot_password function and password generator
4. **papers/templates/papers/forgot_password.html**: New forgot password page
5. **papers/templates/papers/login.html**: Added "Forgot Password?" link
6. **papers/urls.py**: Added forgot password route

## Need Help?

If you encounter issues:
1. Check the Django server console for error messages
2. Verify your .env file has correct credentials
3. Make sure 2FA is enabled on your Google account
4. Try generating a new App Password
5. Check if your Gmail account has "Less secure app access" disabled (it should be disabled - that's why we use App Passwords)

---

**Last Updated**: October 23, 2025
**Feature Version**: 1.0
