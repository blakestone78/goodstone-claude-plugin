"""ParcelPro browser automation for creating shipping labels."""

import os
from datetime import datetime
from playwright.async_api import async_playwright, Page

from ..config import settings
from ..utils.logging import logger


# Directory for saved labels
LABELS_DIR = "labels"
os.makedirs(LABELS_DIR, exist_ok=True)


async def create_shipping_label(address: str, item_value: float) -> tuple[str, str]:
    """
    Create shipping label via ParcelPro browser automation.

    Args:
        address: Formatted shipping address
        item_value: Declared value for insurance

    Returns:
        Tuple of (tracking_number, label_file_path)
    """
    async with async_playwright() as p:
        # Launch browser in headless mode
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            # Login to ParcelPro
            await login(page)

            # Navigate to new shipment
            await navigate_to_new_shipment(page)

            # Fill sender info
            await fill_sender_info(page)

            # Fill recipient info
            await fill_recipient_info(page, address)

            # Fill package details
            await fill_package_details(page, item_value)

            # Select FedEx Express with signature
            await select_shipping_options(page)

            # Generate label
            tracking_number = await generate_label(page)

            # Download label
            label_path = await download_label(page, tracking_number)

            logger.info(f"Label created: {tracking_number}")
            return tracking_number, label_path

        except Exception as e:
            # Save screenshot for debugging
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = f"{LABELS_DIR}/error_{timestamp}.png"
            await page.screenshot(path=screenshot_path)
            logger.error(f"ParcelPro automation failed. Screenshot: {screenshot_path}")
            raise

        finally:
            await browser.close()


async def login(page: Page):
    """Log into ParcelPro."""
    logger.info("Logging into ParcelPro...")

    await page.goto("https://www.parcelpro.com/login")  # Adjust URL as needed
    await page.wait_for_load_state("networkidle")

    # Fill login form - adjust selectors based on actual ParcelPro UI
    await page.fill('input[name="email"], input[type="email"]', settings.parcelpro_email)
    await page.fill('input[name="password"], input[type="password"]', settings.parcelpro_password)

    # Click login button
    await page.click('button[type="submit"], input[type="submit"]')

    # Wait for dashboard to load
    await page.wait_for_load_state("networkidle")
    await page.wait_for_timeout(2000)  # Extra wait for any redirects

    logger.info("Logged into ParcelPro")


async def navigate_to_new_shipment(page: Page):
    """Navigate to new shipment page."""
    logger.info("Navigating to new shipment...")

    # Adjust selector based on actual ParcelPro UI
    # Common patterns: "New Shipment", "Create Shipment", "Ship Now"
    await page.click('text="New Shipment"')
    await page.wait_for_load_state("networkidle")


async def fill_sender_info(page: Page):
    """Fill in GOODSTONE sender information."""
    logger.info("Filling sender info...")

    # These selectors need to be adjusted based on actual ParcelPro form
    # Using placeholder selectors - inspect ParcelPro UI to get real ones

    await page.fill('#sender_name, [name="sender_name"]', settings.sender_name)
    await page.fill('#sender_street, [name="sender_street"]', settings.sender_street)
    await page.fill('#sender_city, [name="sender_city"]', settings.sender_city)
    await page.fill('#sender_state, [name="sender_state"]', settings.sender_state)
    await page.fill('#sender_zip, [name="sender_zip"]', settings.sender_zip)
    await page.fill('#sender_phone, [name="sender_phone"]', settings.sender_phone)


async def fill_recipient_info(page: Page, address: str):
    """Fill in recipient shipping address."""
    logger.info("Filling recipient info...")

    # Parse address lines
    lines = address.strip().split("\n")

    # Expected format:
    # Name (optional)
    # Street Address
    # City, State ZIP
    # Phone: xxx (optional)

    name = ""
    street = ""
    city = ""
    state = ""
    zip_code = ""
    phone = ""

    for i, line in enumerate(lines):
        line = line.strip()
        if line.lower().startswith("phone:"):
            phone = line.split(":", 1)[1].strip()
        elif "," in line and any(c.isdigit() for c in line):
            # City, State ZIP line
            import re
            match = re.match(r"(.+),\s*([A-Z]{2})\s*(\d{5}(?:-\d{4})?)", line)
            if match:
                city = match.group(1)
                state = match.group(2)
                zip_code = match.group(3)
        elif i == 0 and len(lines) > 2:
            # First line is name if we have multiple lines
            name = line
        else:
            # Assume it's street address
            if not street:
                street = line

    # Fill form - adjust selectors based on actual ParcelPro UI
    if name:
        await page.fill('#recipient_name, [name="recipient_name"]', name)
    await page.fill('#recipient_street, [name="recipient_street"]', street)
    await page.fill('#recipient_city, [name="recipient_city"]', city)
    await page.fill('#recipient_state, [name="recipient_state"]', state)
    await page.fill('#recipient_zip, [name="recipient_zip"]', zip_code)
    if phone:
        await page.fill('#recipient_phone, [name="recipient_phone"]', phone)


async def fill_package_details(page: Page, item_value: float):
    """Fill in package details."""
    logger.info("Filling package details...")

    # Adjust based on actual ParcelPro form
    # Declared value for insurance
    await page.fill('#declared_value, [name="declared_value"]', str(item_value))

    # Weight - you may need to get this from Monday.com or use a default
    # For jewelry, often under 1 lb
    await page.fill('#weight, [name="weight"]', "1")


async def select_shipping_options(page: Page):
    """Select FedEx Express with signature required."""
    logger.info("Selecting shipping options...")

    # Select FedEx Express - adjust based on actual UI
    # Could be a dropdown, radio buttons, or cards
    await page.click('text="FedEx Express"')

    # Enable signature required - adjust based on actual UI
    # Could be checkbox, toggle, or dropdown
    signature_checkbox = page.locator('[name="signature_required"], #signature_required')
    if await signature_checkbox.count() > 0:
        await signature_checkbox.check()
    else:
        # Try clicking text
        await page.click('text="Signature Required"')


async def generate_label(page: Page) -> str:
    """Submit form and get tracking number."""
    logger.info("Generating label...")

    # Click create/generate button - adjust selector
    await page.click('button:has-text("Create"), button:has-text("Generate"), button:has-text("Ship")')

    # Wait for confirmation page
    await page.wait_for_load_state("networkidle")
    await page.wait_for_timeout(3000)

    # Extract tracking number - adjust based on actual confirmation page
    # Look for tracking number pattern
    tracking_element = page.locator('[data-tracking], .tracking-number, text=/\\d{12,}/')

    if await tracking_element.count() > 0:
        tracking_number = await tracking_element.first.text_content()
        return tracking_number.strip()

    # Fallback: search page content for FedEx tracking pattern
    content = await page.content()
    import re
    match = re.search(r"\b(\d{12,15})\b", content)
    if match:
        return match.group(1)

    raise Exception("Could not find tracking number on confirmation page")


async def download_label(page: Page, tracking_number: str) -> str:
    """Download the shipping label PDF."""
    logger.info("Downloading label...")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    label_path = f"{LABELS_DIR}/{tracking_number}_{timestamp}.pdf"

    # Look for download/print button - adjust selector
    async with page.expect_download() as download_info:
        await page.click('text="Download", text="Print Label", button:has-text("PDF")')

    download = await download_info.value
    await download.save_as(label_path)

    logger.info(f"Label saved to {label_path}")
    return label_path
