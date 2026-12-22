# Launch checklist

## What is already in the repository

- Telegram bot entry point and menu.
- User-scoped SQLite data storage.
- Search history and saved marketplace links.
- Link host validation and product identity matching.
- Offer comparison utility that refuses title-only matches.
- Price history and tracking database schema.
- Price-drop decision helper.
- Marketplace adapter registry with provider-failure isolation.
- Unit tests, import smoke tests, Ruff lint, and GitHub Actions matrix.

## External blockers before a real public launch

- [ ] Create the Telegram bot in @BotFather and set BOT_TOKEN in the hosting environment.
- [ ] Ozon: obtain approval and commercial terms for Statistics API access; do not assume free access.
- [ ] Wildberries: obtain written confirmation of an authorized public-catalog/price data source for a consumer comparison service. Seller tokens only expose the relevant seller's data and are not a shared public catalog.
- [ ] Yandex Market: obtain a supported public-catalog search/price source. The referral API is for referral links and order statistics; it is not the former public product search API.
- [ ] Photo search: choose and configure a vision provider or a self-hosted model; add its key only as a hosting secret.
- [ ] Confirm the hosting plan supports a persistent worker and persistent disk for SQLite.
- [ ] Run end-to-end tests with the actual Telegram bot and approved marketplace credentials.
- [ ] Add monitoring, database backup, error alerts, privacy policy, and terms before accepting public users or payments.

## Release rule

Do not turn on a marketplace adapter until its data source, commercial use rights, request limits, fields, and update frequency have been confirmed. Do not display an estimated or cached price as a live price. A price must include its currency, product URL, and observation timestamp.
