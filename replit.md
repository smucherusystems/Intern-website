# Attachment Finder Kenya

A web platform that connects Kenyan students with industrial attachment (internship) opportunities. It automates the application process, manages student profiles, and handles payments via M-Pesa.

## Architecture

- **Frontend**: React 18 + TypeScript + Vite, styled with Tailwind CSS + shadcn/ui components
- **Backend**: FastAPI (Python 3.12) with SQLite database
- **Auth**: JWT tokens
- **Payments**: M-Pesa Daraja API integration
- **Email**: aiosmtplib for async email delivery to companies

## Project Structure

```
attachment-finder-client/    # React/Vite frontend (port 5000)
attachment-finder-api/       # FastAPI backend (port 8000)
  app/
    routers/     # API routes (auth, students, companies, applications, payments, admin)
    services/    # Email and M-Pesa integrations
    main.py      # App entry point
    database.py  # SQLite setup + schema
    config.py    # Environment config
```

## Running Locally

Two workflows are configured:
- **Start application** — Frontend on port 5000 (`npm run dev` in `attachment-finder-client/`)
- **Backend API** — FastAPI on port 8000 (`uvicorn app.main:app` in `attachment-finder-api/`)

## Environment Variables

Set in `attachment-finder-api/.env`:
- `DATABASE_PATH` — SQLite file path (default: `./data/app.db`)
- `UPLOAD_DIR` — Document uploads directory (default: `./data/uploads`)
- `SECRET_KEY` — JWT secret key
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` — Email config
- `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_SHORTCODE`, `MPESA_PASSKEY` — M-Pesa API
- `MPESA_CALLBACK_URL` — M-Pesa payment callback URL

## Default Admin Account

- Email: `admin@attachmentfinder.co.ke`
- Password: set in database seed (bcrypt hash)
