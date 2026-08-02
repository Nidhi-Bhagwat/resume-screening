"""
email_handler.py — Bulk email sending for candidate feedback.

Features:
  - Individual email sending (one email per candidate)
  - Template placeholder rendering
  - Report link generation
  - Email sent tracking
  - No multi-recipient emails (security)
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from database import mark_email_sent
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def render_email_template(template_text, candidate_name, report_link):
    """
    Render email template by replacing placeholders.
    
    Args:
        template_text (str): Email template with {{candidate_name}} and {{report_link}}
        candidate_name (str): Candidate name.
        report_link (str): URL to candidate's report.
    
    Returns:
        str: Rendered email body.
    """
    rendered = template_text.replace("{{candidate_name}}", candidate_name)
    rendered = rendered.replace("{{report_link}}", report_link)
    return rendered


def send_email(recipient_email, recipient_name, subject, body, report_id):
    """
    Send individual email to a single candidate via SMTP.
    
    IMPORTANT: This sends ONE email to ONE recipient only (no multi-recipient groups).
    
    Supports:
    - Gmail (with app password)
    - Outlook/Office365
    - SendGrid
    - Custom SMTP servers
    
    Args:
        recipient_email (str): Candidate email.
        recipient_name (str): Candidate name.
        subject (str): Email subject.
        body (str): Email body (with placeholders filled).
        report_id (int): Candidate ID for tracking.
    
    Returns:
        bool: True if sent successfully, False otherwise.
    """
    try:
        # Get SMTP configuration from environment variables
        smtp_server = os.environ.get("SMTP_SERVER")
        smtp_port = os.environ.get("SMTP_PORT")
        sender_email = os.environ.get("SENDER_EMAIL")
        sender_password = os.environ.get("SENDER_PASSWORD")
        use_tls = os.environ.get("SMTP_USE_TLS", "True").lower() == "true"
        
        # Validate required configuration
        if not all([smtp_server, smtp_port, sender_email, sender_password]):
            print(f"[ERROR] Missing SMTP configuration. Please set: SMTP_SERVER, SMTP_PORT, SENDER_EMAIL, SENDER_PASSWORD")
            return False
        
        sender_name = os.environ.get("SENDER_NAME", "AI Resume Intelligence")
        
        # Create message
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{sender_name} <{sender_email}>"
        msg["To"] = f"{recipient_name} <{recipient_email}>"
        
        # Add plain text body
        text_part = MIMEText(body, "plain")
        msg.attach(text_part)
        
        # Connect and send email
        smtp_port = int(smtp_port)
        
        if use_tls:
            # Use SMTP with TLS (port 587 typical for Gmail, Outlook, etc.)
            server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
            server.starttls()
        else:
            # Use SMTP_SSL (port 465)
            server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10)
        
        # Login to SMTP server
        server.login(sender_email, sender_password)
        
        # Send email
        server.sendmail(sender_email, recipient_email, msg.as_string())
        server.quit()
        
        # Mark as sent in database
        mark_email_sent(report_id)
        
        print(f"[✓ SENT] Email to {recipient_email}")
        return True
    
    except smtplib.SMTPAuthenticationError:
        print(f"[✗ FAILED] SMTP authentication failed. Check SENDER_EMAIL and SENDER_PASSWORD.")
        return False
    except smtplib.SMTPException as smtp_error:
        print(f"[✗ FAILED] SMTP error for {recipient_email}: {str(smtp_error)}")
        return False
    except Exception as e:
        print(f"[✗ FAILED] Error sending to {recipient_email}: {str(e)}")
        return False


def send_bulk_feedback_emails(candidates, template_text, subject, base_url):
    """
    Send individual feedback emails to multiple candidates.
    
    IMPORTANT: Each candidate receives ONE email individually (not BCC/CC).
    
    Args:
        candidates (list): List of candidate dicts with id, name, email.
        template_text (str): Email template with {{candidate_name}} and {{report_link}}.
        subject (str): Email subject.
        base_url (str): Base URL for report links (e.g., http://localhost:5000).
    
    Returns:
        dict: {'sent': count, 'failed': count, 'results': [list of results]}
    """
    results = {
        "sent": 0,
        "failed": 0,
        "results": []
    }
    
    for candidate in candidates:
        candidate_id = candidate.get("id")
        name = candidate.get("name")
        email = candidate.get("email")
        
        if not email:
            results["results"].append({
                "candidate_id": candidate_id,
                "name": name,
                "email": email,
                "status": "failed",
                "reason": "No email address"
            })
            results["failed"] += 1
            continue
        
        # Generate unique report link
        report_link = f"{base_url}/report/{candidate_id}"
        
        # Render template
        body = render_email_template(template_text, name, report_link)
        
        # Send individual email
        success = send_email(email, name, subject, body, candidate_id)
        
        if success:
            results["sent"] += 1
            results["results"].append({
                "candidate_id": candidate_id,
                "name": name,
                "email": email,
                "status": "sent",
                "report_link": report_link
            })
        else:
            results["failed"] += 1
            results["results"].append({
                "candidate_id": candidate_id,
                "name": name,
                "email": email,
                "status": "failed",
                "reason": "SMTP error"
            })
    
    return results


def validate_template(template_text):
    """
    Validate that template has required placeholders.
    
    Args:
        template_text (str): Email template.
    
    Returns:
        dict: {'valid': bool, 'missing': [list of missing placeholders]}
    """
    required = ["{{candidate_name}}", "{{report_link}}"]
    missing = [p for p in required if p not in template_text]
    
    return {
        "valid": len(missing) == 0,
        "missing": missing
    }
