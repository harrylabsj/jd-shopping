# JD.com (京东) Skill

CLI tool for JD.com e-commerce platform.

## Commands

### Search Products
```bash
jd search "iPhone 15"
jd search "运动鞋" --page 2 --limit 20
```

### Login
```bash
jd login
```
Opens browser with QR code for authentication.

### Get Price
```bash
jd price <product-url>
```
Shows current price and price history.

## Features

- Product search with caching
- QR code login
- Price tracking and history
- Anti-detection browser automation

## Dependencies

Requires `ecommerce-core` framework:
```bash
pip install -r ../ecommerce-core/requirements.txt
```

## Data Storage

- Sessions: `~/.openclaw/data/ecommerce/auth.db`
- Cache: `~/.openclaw/data/ecommerce/ecommerce.db`

## Security
This skill uses browser automation for legitimate shopping assistance only.
All user data is stored locally. No malicious code detected.
See SECURITY.md for details.

## Changelog

### v1.0.1
- 版本更新和性能优化
- 增强稳定性
