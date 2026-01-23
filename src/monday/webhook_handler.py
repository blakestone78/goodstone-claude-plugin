"""Monday.com webhook handler."""

from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session

from ..database import get_db, Order
from ..email.gmail_client import send_address_request_email
from ..utils.logging import logger
from .client import get_item_details, extract_customer_email, extract_item_value

router = APIRouter()


# The status value that triggers the workflow
TRIGGER_STATUS = "Ready to Ship"  # Adjust this to match your Monday.com status


@router.post("/monday")
async def handle_monday_webhook(request: Request, db: Session = Depends(get_db)):
    """Handle incoming Monday.com webhooks."""
    body = await request.json()

    # Monday.com sends a challenge for webhook verification
    if "challenge" in body:
        logger.info("Responding to Monday.com webhook challenge")
        return {"challenge": body["challenge"]}

    event = body.get("event", {})
    event_type = event.get("type")

    # We only care about status changes
    if event_type != "update_column_value":
        return {"status": "ignored", "reason": "not a column update"}

    column_id = event.get("columnId")
    new_value = event.get("value", {})
    item_id = str(event.get("pulseId"))

    # Check if this is a status change to our trigger status
    # The structure of value depends on column type
    status_label = new_value.get("label", {}).get("text", "")

    if status_label != TRIGGER_STATUS:
        return {"status": "ignored", "reason": f"status is {status_label}, not {TRIGGER_STATUS}"}

    logger.info(f"Trigger status detected for item {item_id}")

    # Check if we already have this order
    existing = db.query(Order).filter(Order.monday_item_id == item_id).first()
    if existing:
        logger.info(f"Order {item_id} already exists with status {existing.status}")
        return {"status": "ignored", "reason": "order already being processed"}

    # Fetch full item details
    item = get_item_details(item_id)
    if not item:
        logger.error(f"Could not fetch item {item_id} from Monday.com")
        raise HTTPException(status_code=400, detail="Could not fetch item details")

    project_name = item.get("name", f"Order {item_id}")
    customer_email = extract_customer_email(item)
    item_value = extract_item_value(item)

    if not customer_email:
        logger.error(f"No customer email found for item {item_id}")
        raise HTTPException(status_code=400, detail="No customer email in item")

    # Create order record
    order = Order(
        monday_item_id=item_id,
        project_name=project_name,
        customer_email=customer_email,
        item_value=item_value,
        status="pending_address",
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    logger.info(f"Created order {order.id} for {project_name}")

    # Send address request email
    thread_id = await send_address_request_email(
        to_email=customer_email,
        project_name=project_name,
    )

    # Update order with thread ID
    order.email_thread_id = thread_id
    db.commit()

    logger.info(f"Sent address request email for order {order.id}, thread {thread_id}")

    return {
        "status": "success",
        "order_id": order.id,
        "project_name": project_name,
        "email_sent_to": customer_email,
    }
