# GOODSTONE Order Automation

Automated shipping workflow for GOODSTONE jewelry orders.

## What It Does

When a project in Monday.com is marked "ready":
1. Emails customer requesting shipping address
2. Monitors for reply and extracts address
3. Creates shipping label via ParcelPro (FedEx Express, signature required)
4. Notifies blake@goodstoneinc.com that label is ready

## Setup

### Prerequisites
- Python 3.11+
- Google Cloud project with Gmail API enabled
- Monday.com developer account
- ParcelPro account credentials

### Installation

```bash
# Clone and enter directory
cd goodstone-order-automation

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Copy environment template
cp .env.example .env
# Edit .env with your credentials
```

### Configuration

Edit `.env` with your credentials:
- Monday.com API key and board IDs
- Gmail OAuth credentials
- ParcelPro login credentials

### Running

```bash
# Development
uvicorn src.main:app --reload

# Production
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## Documentation

See `docs/implementation-plan.md` for full technical details.

## Project Structure

```
src/
├── main.py              # FastAPI app
├── config.py            # Environment config
├── database.py          # SQLite setup
├── monday/              # Monday.com integration
├── email/               # Gmail integration
├── shipping/            # ParcelPro automation
└── utils/               # Logging, helpers
```
