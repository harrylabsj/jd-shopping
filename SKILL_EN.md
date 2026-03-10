---
name: jd-ec
description: "CLI tool for JD.com e-commerce platform - search products, track prices, and manage authentication"
---

# JD.com Skill

A command-line interface for JD.com (京东), one of China's largest e-commerce platforms. This skill enables automated product search, price tracking, and authentication management.

## Description

JD.com is a comprehensive CLI tool designed for interacting with the JD.com e-commerce platform. It provides product search capabilities with intelligent caching, real-time price tracking with historical data, and secure QR code authentication. The tool is ideal for price comparison, market research, and automated shopping workflows.

### Use Cases

- **Price Monitoring**: Track product prices over time to find the best buying opportunity
- **Product Research**: Search and compare products across JD.com's vast inventory
- **Market Analysis**: Extract pricing data for competitive analysis
- **Automation**: Build automated shopping or repricing scripts

## Installation

```bash
# Install the ecommerce-core dependency first
pip install -r ../ecommerce-core/requirements.txt

# Install the JD skill
pip install -e .
```

## Usage

### Commands

#### Search Products
```bash
jd search "iPhone 15"
jd search "运动鞋" --page 2 --limit 20
```

Search for products by keyword. Supports pagination and result limit control.

- **Arguments:**
  - `query` - Search keyword (required)
  - `--page` - Page number (default: 1)
  - `--limit` - Number of results per page (default: 20)

#### Login
```bash
jd login
```

Authenticate with JD.com using QR code. Opens a browser window with a QR code that can be scanned with the JD.com mobile app. Session tokens are securely stored for future use.

#### Get Price
```bash
jd price <product-url>
```

Fetch current price and historical price data for a specific product.

- **Arguments:**
  - `product-url` - Full JD.com product URL (required)

**Example:**
```bash
jd price "https://item.jd.com/100086924064.html"
```

## Features

- **Product Search with Caching**: Fast repeated searches using intelligent caching to reduce API calls and improve response time
- **QR Code Login**: Secure browser-based authentication via QR code scanning
- **Price Tracking & History**: Monitor price changes over time with historical data visualization
- **Anti-Detection Browser Automation**: Stealth browser automation that mimics human behavior to avoid detection
- **Session Management**: Persistent authentication tokens for seamless re-authentication

## Examples

### Basic Product Search
```bash
# Search for a specific product
jd search "wireless headphones"

# Search with custom pagination
jd search "laptop" --page 3 --limit 50
```

### Price Monitoring
```bash
# Get current price and history for a product
jd price "https://item.jd.com/100086924064.html"

# Check if price dropped
jd price "https://item.jd.com/1.0.100000.html" | grep -i "current"
```

### Authentication
```bash
# Initialize login (one-time setup)
jd login
# Browser opens with QR code - scan with JD app
```

## Technical Details

### Data Storage

| Data Type | Location |
|-----------|----------|
| Session Tokens | `~/.openclaw/data/ecommerce/auth.db` |
| Search Cache | `~/.openclaw/data/ecommerce/ecommerce.db` |

### Dependencies

- `ecommerce-core` framework (required)
- Browser automation with anti-detection capabilities
- SQLite for data persistence

### Rate Limiting

The tool implements caching and rate limiting to respect JD.com's terms of service and avoid account restrictions.

### Anti-Detection

All browser automation includes:
- Random delay intervals between actions
- Human-like scrolling and navigation patterns
- User agent rotation
- Request fingerprint randomization