# Attachment Finder Kenya — v2.0

A web platform connecting Kenyan students with industrial attachment (internship) opportunities.
Students apply to companies, track applications through a full lifecycle, and pay via M-Pesa to unlock full company details.

## Architecture

- **Frontend**: React 18 + TypeScript + Vite, styled with Tailwind CSS + shadcn/ui
- **Backend**: FastAPI (Python 3.12) with SQLite database
- **Auth**: JWT tokens with bcrypt password hashing
- **Payments**: M-Pesa Daraja API (STK Push)
- **Email**: aiosmtplib — professional HTML email templates
- **Rate Limiting**: slowapi (IP-based)

## Project Structure

```
attachment-finder-client/     # React/Vite frontend (port 5000)
  src/
    pages/                    # Student + Admin pages
    components/Layout.tsx     # Nav with notifications bell
    context/AuthContext.tsx   # JWT auth state
    services/api.ts           # Axios with Bearer token

attachment-finder-api/        # FastAPI backend (port 8000)
  app/
    routers/
      auth.py                 # Register / Login / Me
      students.py             # Profile + document upload (PDF/DOCX only)
      companies.py            # Public company listing
      applications.py         # Student applications + in-app notifications
      payments.py             # M-Pesa STK push + callback + polling
      admin.py                # Company CRUD + application status + stats
      notifications.py        # CRUD for in-app notifications
    services/
      email_service.py        # HTML email templates (application + notifications)
      mpesa_service.py        # Daraja STK push
    database.py               # SQLite schema + indexes
    schemas.py                # Pydantic models with validators
    config.py                 # Environment config
    main.py                   # App entry with rate limiting
```

## Application Lifecycle

```
Sent → Viewed → Responded → Shortlisted → Accepted → [Pay] → Paid (Details Unlocked)
```

- Admin sets status via the Applications panel; student is notified (email + in-app)
- Payment auto-promotes status to "paid" and unlocks full company details

## Running Locally

Two workflows:
- **Start application** — Frontend on port 5000
- **Backend API** — FastAPI on port 8000

## Environment Variables (attachment-finder-api/.env)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_PATH` | `./data/app.db` | SQLite database |
| `UPLOAD_DIR` | `./data/uploads` | Document storage |
| `SECRET_KEY` | (dev value) | JWT signing |
| `SMTP_HOST` | smtp.gmail.com | Email server |
| `SMTP_PORT` | 587 | Email port |
| `SMTP_USERNAME` | — | Gmail account |
| `SMTP_PASSWORD` | — | Gmail app password |
| `MPESA_CONSUMER_KEY` | — | Daraja API |
| `MPESA_CONSUMER_SECRET` | — | Daraja API |
| `MPESA_SHORTCODE` | 174379 (sandbox) | Paybill/Till |
| `MPESA_PASSKEY` | — | STK push key |
| `MPESA_CALLBACK_URL` | — | Public callback URL |
| `MPESA_ENV` | sandbox | sandbox or production |
| `SUCCESS_FEE` | 500 | KES fee amount |

## Default Admin

- Email: `admin@attachmentfinder.co.ke`
- Password: see database seed (bcrypt hashed)

## v2.0 Improvements

1. **Professional HTML email templates** — responsive, branded, with skill tags and student details
2. **Status notification emails** — auto-sent on viewed/responded/shortlisted/accepted/paid
3. **In-app notification bell** — real-time unread count, dropdown, mark-all-read
4. **Full lifecycle progress bar** — visual 6-step tracker on each application
5. **M-Pesa payment polling** — frontend polls every 5 seconds after STK push
6. **Automatic status promotion** — application moves to "paid" when payment completes
7. **File type validation** — only PDF/DOCX accepted (extension + MIME + magic bytes check)
8. **Phone number validation** — Kenyan number format enforced (schema + UI)
9. **Password strength validation** — minimum 8 characters required
10. **Rate limiting** — slowapi middleware prevents abuse
11. **Performance indexes** — SQLite indexes on applications, payments, notifications
12. **Admin improvements** — revenue tracking, verified/total company split, recent applications feed
13. **Company verification toggle** — dedicated endpoint to verify/unverify companies
14. **Payment for-application endpoint** — allows polling by application ID
