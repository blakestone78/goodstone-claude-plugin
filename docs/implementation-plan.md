# GOODSTONE Order Automation - Implementation Plan

## Project Overview

Automate the shipping workflow when a Monday.com project is marked "ready":
1. Email customer requesting shipping address (FedEx Express, signature required)
2. Monitor for customer reply and extract address
3. Log into ParcelPro, create shipping label
4. Notify blake@goodstoneinc.com that label is printed

---

## Architecture

```
┌─────────────────┐     Webhook      ┌──────────────────────────────────────┐
│   Monday.com    │ ───────────────▶ │           Python Server              │
│ (status change) │                  │                                      │
└─────────────────┘                  │  ┌─────────────────────────────────┐ │
                                     │  │  1. Webhook Handler             │ │
┌─────────────────┐                  │  │     - Receive status change     │ │
│     Gmail       │                  │  │     - Extract project/customer  │ │
│ orders@...      │ ◀──────────────▶ │  └─────────────────────────────────┘ │
└─────────────────┘                  │                 │                    │
                                     │                 ▼                    │
┌─────────────────┐                  │  ┌─────────────────────────────────┐ │
│   ParcelPro     │                  │  │  2. Email Service               │ │
│   (browser)     │ ◀──────────────▶ │  │     - Send address request      │ │
└─────────────────┘                  │  │     - Monitor for replies       │ │
                                     │  │     - Parse address from reply  │ │
                                     │  └─────────────────────────────────┘ │
                                     │                 │                    │
                                     │                 ▼                    │
                                     │  ┌─────────────────────────────────┐ │
                                     │  │  3. Shipping Automation         │ │
                                     │  │     - Browser automation        │ │
                                     │  │     - Fill ParcelPro form       │ │
                                     │  │     - Generate/print label      │ │
                                     │  └─────────────────────────────────┘ │
                                     │                 │                    │
                                     │                 ▼                    │
                                     │  ┌─────────────────────────────────┐ │
                                     │  │  4. Notification                │ │
                                     │  │     - Email Blake confirmation  │ │
                                     │  └─────────────────────────────────┘ │
                                     └──────────────────────────────────────┘
```

---

## Tech Stack

| Component | Technology | Reason |
|-----------|------------|--------|
| Language | Python 3.11+ | Best automation libraries |
| Web Framework | FastAPI | Async support, easy webhooks |
| Browser Automation | Playwright | More reliable than Selenium |
| Email | Gmail API | Full access, better than SMTP |
| Database | SQLite | Simple, no external dependency |
| Task Queue | APScheduler | Email polling, retry logic |
| Hosting | Railway or Render | Easy deploy, supports browsers |

---

## Phase 1: Project Setup & Monday.com Integration

### 1.1 Environment Setup
- [ ] Initialize Python project with virtual environment
- [ ] Set up dependency management (requirements.txt / pyproject.toml)
- [ ] Create .env configuration for secrets
- [ ] Set up logging infrastructure

### 1.2 Monday.com Webhook
- [ ] Create Monday.com developer account/app
- [ ] Configure webhook subscription for status changes
- [ ] Build FastAPI endpoint to receive webhooks
- [ ] Parse webhook payload to extract:
  - Project name
  - Customer email
  - Item value (if available)
  - Any other relevant fields

### 1.3 Database Schema
- [ ] Create SQLite database for tracking orders
- [ ] Schema:
  ```sql
  CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    monday_item_id TEXT UNIQUE,
    project_name TEXT,
    customer_email TEXT,
    customer_address TEXT,
    item_value DECIMAL,
    status TEXT,  -- pending_address, address_received, label_created, notified
    email_thread_id TEXT,
    tracking_number TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
  );
  ```

### Deliverables
- Working webhook endpoint
- Order tracking database
- Logging system

---

## Phase 2: Gmail Integration

### 2.1 Gmail API Setup
- [ ] Create Google Cloud project
- [ ] Enable Gmail API
- [ ] Create OAuth 2.0 credentials
- [ ] Implement token refresh flow
- [ ] Test with orders@goodstoneinc.com

### 2.2 Outbound Email (Address Request)
- [ ] Create email template:
  ```
  Subject: Shipping Information Needed - [Project Name] | GOODSTONE

  Hi [Customer Name],

  Your order [Project Name] is ready to ship!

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
  ```
- [ ] Implement send function with Gmail API
- [ ] Store thread ID for reply tracking

### 2.3 Inbound Email (Reply Monitoring)
- [ ] Implement Gmail polling (every 2-5 minutes)
- [ ] Filter for replies to our sent emails (using thread ID)
- [ ] Parse reply to extract address components:
  - Option A: Structured parsing (if customer follows format)
  - Option B: LLM extraction (Claude API for free-form replies)
  - Option C: Both with fallback
- [ ] Update order status in database
- [ ] Handle edge cases:
  - Multiple replies
  - Incomplete address
  - Questions instead of address

### 2.4 Address Validation
- [ ] Basic validation (all fields present)
- [ ] Optional: USPS address validation API
- [ ] If invalid, send follow-up email requesting clarification

### Deliverables
- Gmail API client with OAuth
- Email templates
- Reply monitoring system
- Address parser

---

## Phase 3: ParcelPro Browser Automation

### 3.1 Playwright Setup
- [ ] Install Playwright with Chromium
- [ ] Configure for headless operation
- [ ] Set up screenshot capture for debugging

### 3.2 ParcelPro Login
- [ ] Implement login flow
- [ ] Handle 2FA if required (may need manual setup)
- [ ] Session management / cookie persistence
- [ ] Detect and handle session expiry

### 3.3 Label Creation Flow
- [ ] Navigate to new shipment page
- [ ] Fill in sender info (GOODSTONE address)
- [ ] Fill in recipient info from parsed address:
  - Name
  - Street address
  - City, State, ZIP
  - Phone
- [ ] Fill in package details:
  - Item value
  - Weight (may need from Monday.com or default)
  - Dimensions (if required)
- [ ] Select FedEx Express
- [ ] Enable signature required
- [ ] Generate label
- [ ] Download/save label PDF
- [ ] Extract tracking number

### 3.4 Error Handling
- [ ] Screenshot on failure
- [ ] Retry logic with exponential backoff
- [ ] Alert if automation fails (email to Blake)
- [ ] Manual fallback instructions

### Deliverables
- ParcelPro automation script
- Label PDF storage
- Tracking number extraction

---

## Phase 4: Notification System

### 4.1 Success Notification
- [ ] Email template:
  ```
  Subject: ✓ Label Printed - [Project Name]

  [Project Name]'s shipping label is printed and ready.

  Customer: [Customer Email]
  Ship to: [Address]
  Tracking: [Tracking Number]

  Label saved at: [file path or link]
  ```
- [ ] Send to blake@goodstoneinc.com

### 4.2 Failure Notifications
- [ ] Email Blake if:
  - Customer hasn't replied in X days
  - Address parsing failed
  - ParcelPro automation failed
  - Any critical errors

### 4.3 Status Dashboard (Optional)
- [ ] Simple web page showing order statuses
- [ ] Accessible at /dashboard endpoint

### Deliverables
- Notification emails
- Error alerting

---

## Phase 5: Deployment & Testing

### 5.1 Local Testing
- [ ] End-to-end test with test Monday.com board
- [ ] Test email flow with test account
- [ ] Test ParcelPro with real credentials (careful!)

### 5.2 Deployment
- [ ] Choose hosting: Railway (recommended) or Render
- [ ] Set up environment variables
- [ ] Configure Playwright for cloud (may need specific buildpack)
- [ ] Set up domain/URL for webhooks
- [ ] Configure Monday.com webhook URL

### 5.3 Monitoring
- [ ] Set up logging to file/service
- [ ] Health check endpoint
- [ ] Daily summary email (optional)

### Deliverables
- Deployed application
- Monitoring setup
- Documentation

---

## Configuration Required

### Monday.com
- API key
- Board ID
- Status column ID (which status triggers the workflow)
- Customer email column ID
- Project name column ID
- Item value column ID

### Gmail
- OAuth client ID
- OAuth client secret
- Refresh token for orders@goodstoneinc.com

### ParcelPro
- Login email
- Login password
- GOODSTONE sender address

### General
- Blake's notification email: blake@goodstoneinc.com

---

## File Structure

```
goodstone-order-automation/
├── docs/
│   └── implementation-plan.md      # This file
├── src/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app entry point
│   ├── config.py                   # Environment config
│   ├── database.py                 # SQLite setup
│   ├── monday/
│   │   ├── __init__.py
│   │   ├── webhook_handler.py      # Process incoming webhooks
│   │   └── client.py               # Monday.com API client
│   ├── email/
│   │   ├── __init__.py
│   │   ├── gmail_client.py         # Gmail API wrapper
│   │   ├── templates.py            # Email templates
│   │   └── reply_parser.py         # Extract address from replies
│   ├── shipping/
│   │   ├── __init__.py
│   │   └── parcelpro_automation.py # Playwright automation
│   └── utils/
│       ├── __init__.py
│       └── logging.py              # Logging configuration
├── tests/
│   ├── __init__.py
│   ├── test_webhook.py
│   ├── test_email.py
│   └── test_shipping.py
├── labels/                         # Generated label PDFs
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| ParcelPro UI changes | Screenshot debugging, version pin Playwright |
| Gmail API rate limits | Batch requests, respect quotas |
| Customer sends incomplete address | Validation + follow-up email |
| Browser automation detected | Use stealth mode, realistic delays |
| Server goes down | Health checks, restart policies |

---

## Success Criteria

- [ ] Status change in Monday.com triggers email within 1 minute
- [ ] Customer reply processed within 5 minutes
- [ ] Label created and Blake notified within 2 minutes of address receipt
- [ ] <5% manual intervention rate
- [ ] All errors logged and alerted

---

## Next Steps

1. Review this plan
2. Set up Monday.com developer access
3. Set up Google Cloud project for Gmail API
4. Get ParcelPro login credentials ready
5. Begin Phase 1 implementation
