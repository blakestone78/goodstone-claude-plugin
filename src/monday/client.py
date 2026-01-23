"""Monday.com API client."""

from monday import MondayClient

from ..config import settings


client = MondayClient(settings.monday_api_key)


def get_item_details(item_id: str) -> dict:
    """Fetch full item details from Monday.com."""
    query = f"""
    query {{
        items(ids: [{item_id}]) {{
            id
            name
            column_values {{
                id
                text
                value
            }}
        }}
    }}
    """
    response = client.execute(query)
    if response.get("data", {}).get("items"):
        return response["data"]["items"][0]
    return {}


def extract_customer_email(item: dict) -> str | None:
    """Extract customer email from item column values."""
    for col in item.get("column_values", []):
        if col["id"] == settings.monday_email_column_id:
            return col.get("text")
    return None


def extract_item_value(item: dict) -> float | None:
    """Extract item value from item column values."""
    for col in item.get("column_values", []):
        if col["id"] == settings.monday_item_value_column_id:
            try:
                return float(col.get("text", 0))
            except (ValueError, TypeError):
                return None
    return None
