# 📧 Email Verification & SMTP Configuration

This document explains how email verification works in the MTC API and how it can be configured
for development, testing, and production environments.

---

## 🔧 Development / Testing Mode (Default)

By default, **email verification is disabled** to simplify local development and evaluation.

This behavior is controlled by the following environment variable:

```env
APP_CONFIG__MAIL__ENABLED=false
```

## When email verification is disabled:

- no real SMTP connection is required,

- no verification emails are sent,

- newly registered users are automatically marked as email-verified,

- all application features (including role requests and admin workflows)
- can be fully tested without external email services.

This mode is recommended for local development, demos, and academic evaluation.


## 📬 Enabling Real Email Verification

To enable real email verification (production-like setup):

1️⃣ Enable email sending

- Set the following variable in .env:

2️⃣ Configure SMTP credentials

Provide valid SMTP configuration in .env:
```env
APP_CONFIG__MAIL__SMTP_HOST=smtp.gmail.com
APP_CONFIG__MAIL__SMTP_PORT=587
APP_CONFIG__MAIL__USERNAME=your_email@gmail.com
APP_CONFIG__MAIL__PASSWORD=your_app_password
APP_CONFIG__MAIL__USE_TLS=true
APP_CONFIG__MAIL__FROM_EMAIL=your_email@gmail.com
APP_CONFIG__MAIL__FROM_NAME=QA Helper
```

## ⚠️ Important (Gmail users):

You must use a Gmail App Password

Regular Gmail passwords will not work