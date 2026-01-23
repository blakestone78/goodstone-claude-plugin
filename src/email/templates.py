"""Email templates for customer communication."""


def address_request_template(project_name: str) -> tuple[str, str]:
    """Generate address request email subject and body."""
    subject = f"Shipping Information Needed - {project_name} | GOODSTONE"

    body = f"""Hi there,

Your order "{project_name}" is ready to ship!

Please reply with your shipping address in this format:

Name:
Street Address:
City:
State:
ZIP Code:
Phone:

Important shipping details:
• Shipping via FedEx Express
• Signature required upon delivery
• Someone must be available to sign

If you have any questions, just reply to this email.

Best,
GOODSTONE Team
"""
    return subject, body


def notification_template(
    project_name: str,
    customer_email: str,
    address: str,
    tracking_number: str,
) -> tuple[str, str]:
    """Generate internal notification email for Blake."""
    subject = f"✓ Label Printed - {project_name}"

    body = f"""{project_name}'s shipping label is printed and ready.

Customer: {customer_email}
Ship to:
{address}

Tracking: {tracking_number}

---
GOODSTONE Order Automation
"""
    return subject, body


def address_followup_template(project_name: str, issue: str) -> tuple[str, str]:
    """Generate follow-up email when address is incomplete."""
    subject = f"Re: Shipping Information Needed - {project_name} | GOODSTONE"

    body = f"""Hi there,

Thank you for your reply! We need a bit more information to ship your order.

{issue}

Could you please provide the complete address in this format?

Name:
Street Address:
City:
State:
ZIP Code:
Phone:

Thank you!

Best,
GOODSTONE Team
"""
    return subject, body
