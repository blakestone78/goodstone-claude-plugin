"""Parse shipping address from email replies."""

import re
from ..utils.logging import logger


def parse_address_from_email(email_body: str) -> str | None:
    """
    Extract shipping address from customer email reply.

    Attempts structured parsing first, falls back to best-effort extraction.
    Returns formatted address string or None if parsing fails.
    """
    if not email_body:
        return None

    # Clean up email body (remove quoted original message)
    body = clean_email_body(email_body)

    # Try structured parsing first
    address = parse_structured_address(body)
    if address:
        return address

    # Fall back to free-form extraction
    address = parse_freeform_address(body)
    if address:
        return address

    logger.warning("Could not parse address from email body")
    return None


def clean_email_body(body: str) -> str:
    """Remove quoted reply text and signatures."""
    lines = body.split("\n")
    cleaned = []

    for line in lines:
        # Stop at common reply markers
        if line.startswith(">"):
            break
        if line.strip().startswith("On ") and " wrote:" in line:
            break
        if line.strip() == "---":
            break
        if "Original Message" in line:
            break
        cleaned.append(line)

    return "\n".join(cleaned)


def parse_structured_address(body: str) -> str | None:
    """Parse address if customer followed our suggested format."""
    fields = {
        "name": None,
        "street": None,
        "city": None,
        "state": None,
        "zip": None,
        "phone": None,
    }

    patterns = {
        "name": r"(?:name|full name)[:\s]+(.+)",
        "street": r"(?:street|address|street address)[:\s]+(.+)",
        "city": r"(?:city)[:\s]+(.+)",
        "state": r"(?:state)[:\s]+(\w{2,})",
        "zip": r"(?:zip|zip code|postal)[:\s]+(\d{5}(?:-\d{4})?)",
        "phone": r"(?:phone|tel|telephone)[:\s]+([\d\-\(\)\s\+]+)",
    }

    body_lower = body.lower()

    for field, pattern in patterns.items():
        match = re.search(pattern, body_lower, re.IGNORECASE)
        if match:
            # Get the original case value from body
            start = match.start(1)
            end = match.end(1)
            # Find corresponding position in original body
            fields[field] = body[start:end].strip()

    # Check if we have minimum required fields
    if fields["street"] and fields["city"] and fields["state"] and fields["zip"]:
        address_parts = []
        if fields["name"]:
            address_parts.append(fields["name"])
        address_parts.append(fields["street"])
        address_parts.append(f"{fields['city']}, {fields['state']} {fields['zip']}")
        if fields["phone"]:
            address_parts.append(f"Phone: {fields['phone']}")

        return "\n".join(address_parts)

    return None


def parse_freeform_address(body: str) -> str | None:
    """
    Attempt to extract address from free-form text.

    This is a best-effort parser for when customers don't follow the format.
    For production, consider using an LLM (Claude API) for better extraction.
    """
    # Look for ZIP code pattern as anchor
    zip_match = re.search(r"\b(\d{5}(?:-\d{4})?)\b", body)
    if not zip_match:
        return None

    # Look for state abbreviation near ZIP
    state_match = re.search(
        r"\b([A-Z]{2})\s*,?\s*" + zip_match.group(1),
        body,
        re.IGNORECASE
    )

    # Look for city, state pattern
    city_state_match = re.search(
        r"([A-Za-z\s]+),?\s*([A-Z]{2})\s*,?\s*(\d{5}(?:-\d{4})?)",
        body
    )

    if city_state_match:
        city = city_state_match.group(1).strip()
        state = city_state_match.group(2)
        zip_code = city_state_match.group(3)

        # Try to find street address (line before city)
        city_pos = city_state_match.start()
        before_city = body[:city_pos].strip()
        lines = [l.strip() for l in before_city.split("\n") if l.strip()]

        if lines:
            # Last non-empty line before city is likely the street
            street = lines[-1]
            # Line before that might be name
            name = lines[-2] if len(lines) > 1 else None

            address_parts = []
            if name and not any(kw in name.lower() for kw in ["hi", "hello", "hey", "thanks"]):
                address_parts.append(name)
            address_parts.append(street)
            address_parts.append(f"{city}, {state} {zip_code}")

            return "\n".join(address_parts)

    return None


def validate_address(address: str) -> tuple[bool, str]:
    """
    Basic address validation.

    Returns (is_valid, error_message).
    For production, consider USPS Address Validation API.
    """
    if not address:
        return False, "No address provided"

    lines = address.strip().split("\n")

    if len(lines) < 2:
        return False, "Address seems incomplete"

    # Check for ZIP code
    if not re.search(r"\d{5}", address):
        return False, "Missing ZIP code"

    # Check for state
    if not re.search(r"\b[A-Z]{2}\b", address):
        return False, "Missing state"

    return True, ""
