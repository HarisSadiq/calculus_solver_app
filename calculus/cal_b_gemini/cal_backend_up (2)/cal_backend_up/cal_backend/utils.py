import smtplib
from email.message import EmailMessage

def send_email(to_email, reset_link, token_value):
    msg = EmailMessage()
    msg['Subject'] = 'Reset Your Password - Calculus Solver App'
    msg['From'] = 'meerharissadiq031@gmail.com'
    msg['To'] = to_email
    
    # Create a user-friendly email with clickable link and manual token entry
    email_body = f"""Password Reset Request

Click this link to reset your password:
{reset_link}

Or manually copy this token and paste it in the Reset Password screen:
Token: {token_value}

Instructions:
1. Click the link above (or copy the token)
2. The app will open automatically
3. Enter your new password
4. Save your new password

This token expires in 15 minutes.

If you didn't request this password reset, please ignore this email.
"""
    
    msg.set_content(email_body)
    
    # HTML version with clickable button/link
    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
          <h2 style="color: #7b5cff;">Password Reset Request</h2>
          
          <p>Click the button below to reset your password:</p>
          
          <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_link}" 
               style="background-color: #7b5cff; color: white; padding: 15px 30px; 
                      text-decoration: none; border-radius: 8px; font-size: 16px; 
                      font-weight: bold; display: inline-block;">
              Reset Password
            </a>
          </div>
          
          <p style="text-align: center; color: #666; font-size: 14px;">
            Or copy this token manually:
          </p>
          
          <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; 
                      font-family: monospace; font-size: 16px; margin: 20px 0; 
                      text-align: center; word-break: break-all; border: 2px solid #ddd;">
            {token_value}
          </div>
          
          <h3 style="color: #7b5cff;">Instructions:</h3>
          <p><strong>Option 1 - Web Browser (Recommended):</strong></p>
          <ol style="padding-left: 20px;">
            <li>Click the "Reset Password" button above</li>
            <li>A web page will open in your browser</li>
            <li>Enter your new password</li>
            <li>Click "Reset Password"</li>
          </ol>
          
          
          <p style="color: #ff6b35; font-weight: bold;">
            ⏰ This token expires in 15 minutes.
          </p>
          
          <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
          
          <p style="color: #666; font-size: 12px;">
            If you didn't request this password reset, please ignore this email.
          </p>
        </div>
      </body>
    </html>
    """
    msg.add_alternative(html_body, subtype='html')

    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login('meerharissadiq031@gmail.com', 'dgwx utsm hewr pnhm')  # Use Gmail App Password
        smtp.send_message(msg)
