"""Gmail API client for sending and receiving emails."""

import base64
from email.mime.text import MIMEText

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from ..config import settings
from ..utils.logging import logger
from .templates import address_request_template, notification_template


def get_gmail_service():
    """Create Gmail API service with OAuth credentials."""
    creds = Credentials(
        token=None,
        refresh_token=settings.gmail_refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.gmail_client_id,
        client_secret=settings.gmail_client_secret,
    )
    return build("gmail", "v1", credentials=creds)


async def send_address_request_email(to_email: str, project_name: str) -> str:
    """Send address request email to customer. Returns thread ID."""
    service = get_gmail_service()
    subject, body = address_request_template(project_name)

    message = MIMEText(body)
    message["to"] = to_email
    message["from"] = settings.gmail_sender_email
    message["subject"] = subject

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    result = service.users().messages().send(
        userId="me",
        body={"raw": raw}
    ).execute()

    logger.info(f"Sent email to {to_email}, message ID: {result['id']}")
    return result.get("threadId", result["id"])


async def send_notification_email(
    project_name: str,
    customer_email: str,
    address: str,
    tracking_number: str,
) -> None:
    """Send notification to Blake that label is ready."""
    service = get_gmail_service()
    subject, body = notification_template(
        project_name, customer_email, address, tracking_number
    )

    message = MIMEText(body)
    message["to"] = settings.notification_email
    message["from"] = settings.gmail_sender_email
    message["subject"] = subject

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    service.users().messages().send(
        userId="me",
        body={"raw": raw}
    ).execute()

    logger.info(f"Sent notification to {settings.notification_email} for {project_name}")


async def check_for_replies():
    """Check for new replies to our address request emails."""
    from ..database import SessionLocal, Order
    from .reply_parser import parse_address_from_email
    from ..shipping.parcelpro_automation import create_shipping_label

    logger.info("Checking for email replies...")

    db = SessionLocal()
    try:
        # Get orders waiting for address
        pending_orders = db.query(Order).filter(
            Order.status == "pending_address",
            Order.email_thread_id.isnot(None)
        ).all()

        if not pending_orders:
            logger.debug("No pending orders waiting for address")
            return

        service = get_gmail_service()

        for order in pending_orders:
            # Get thread messages
            thread = service.users().threads().get(
                userId="me",
                id=order.email_thread_id
            ).execute()

            messages = thread.get("messages", [])

            # Look for replies (messages after our initial send)
            if len(messages) <= 1:
                continue  # No reply yet

            # Get the latest message (should be their reply)
            latest_msg = messages[-1]

            # Check if it's from us or from customer
            headers = {h["name"]: h["value"] for h in latest_msg["payload"]["headers"]}
            from_email = headers.get("From", "")

            if settings.gmail_sender_email in from_email:
                continue  # This is our own message, not a reply

            logger.info(f"Found reply for order {order.id}")

            # Extract message body
            body = extract_message_body(latest_msg)

            # Parse address
            address = parse_address_from_email(body)

            if not address:
                logger.warning(f"Could not parse address from reply for order {order.id}")
                # TODO: Send follow-up email asking for clarification
                continue

            # Update order
            order.customer_address = address
            order.status = "address_received"
            db.commit()

            logger.info(f"Address received for order {order.id}")

            # Create shipping label
            try:
                tracking_number, label_path = await create_shipping_label(
                    address=address,
                    item_value=order.item_value or 0,
                )
                order.tracking_number = tracking_number
                order.label_path = label_path
                order.status = "label_created"
                db.commit()

                # Send notification
                await send_notification_email(
                    project_name=order.project_name,
                    customer_email=order.customer_email,
                    address=address,
                    tracking_number=tracking_number,
                )
                order.status = "notified"
                db.commit()

                logger.info(f"Order {order.id} complete - label created, Blake notified")

            except Exception as e:
                logger.error(f"Failed to create label for order {order.id}: {e}")
                order.status = "error"
                db.commit()

    finally:
        db.close()


def extract_message_body(message: dict) -> str:
    """Extract plain text body from Gmail message."""
    payload = message.get("payload", {})

    # Simple message
    if "body" in payload and payload["body"].get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode()

    # Multipart message
    parts = payload.get("parts", [])
    for part in parts:
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode()

    return ""
