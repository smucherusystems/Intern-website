# Attachment Finder Kenya - Architecture Plan

## Tech Stack
- **Frontend**: React.js + Vite + Tailwind CSS + shadcn/ui
- **Backend**: FastAPI (Python) - chosen for deployment compatibility; closest to Django option
- **Database**: SQLite with persistent volume (upgradeable to PostgreSQL)
- **Auth**: JWT-based authentication
- **File Storage**: Local filesystem with S3-ready abstraction
- **Email**: SMTP integration (Gmail-compatible)
- **Payment**: M-Pesa Daraja API integration

## Database Schema

### users
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | Auto-increment |
| email | VARCHAR(255) | Unique |
| password_hash | VARCHAR(255) | bcrypt |
| role | VARCHAR(20) | student / admin |
| is_active | BOOLEAN | Default true |
| created_at | TIMESTAMP | |

### student_profiles
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| user_id | INTEGER FK | -> users |
| full_name | VARCHAR(255) | |
| phone | VARCHAR(20) | |
| course | VARCHAR(255) | |
| institution | VARCHAR(255) | |
| skills | TEXT | JSON array |
| bio | TEXT | |

### documents
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| student_id | INTEGER FK | -> student_profiles |
| doc_type | VARCHAR(50) | cv / transcript / certificate |
| filename | VARCHAR(255) | |
| filepath | VARCHAR(500) | |
| uploaded_at | TIMESTAMP | |

### companies
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| name | VARCHAR(255) | |
| email | VARCHAR(255) | |
| category | VARCHAR(100) | IT, Engineering, Business, etc. |
| location | VARCHAR(255) | |
| description | TEXT | |
| contact_person | VARCHAR(255) | |
| reporting_location | VARCHAR(500) | |
| instructions | TEXT | |
| verified | BOOLEAN | |
| created_at | TIMESTAMP | |

### applications
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| student_id | INTEGER FK | -> student_profiles |
| company_id | INTEGER FK | -> companies |
| status | VARCHAR(50) | sent/viewed/responded/shortlisted/accepted |
| email_sent | BOOLEAN | |
| applied_at | TIMESTAMP | |
| updated_at | TIMESTAMP | |

### payments
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| student_id | INTEGER FK | |
| application_id | INTEGER FK | |
| amount | DECIMAL(10,2) | |
| phone_number | VARCHAR(20) | M-Pesa number |
| mpesa_receipt | VARCHAR(100) | |
| status | VARCHAR(50) | pending/completed/failed |
| created_at | TIMESTAMP | |
| completed_at | TIMESTAMP | |

## API Endpoints

### Auth
- `POST /api/auth/register` - Register student/admin
- `POST /api/auth/login` - Login, returns JWT
- `GET /api/auth/me` - Get current user

### Student Profile
- `GET /api/students/profile` - Get own profile
- `PUT /api/students/profile` - Update profile
- `POST /api/students/documents` - Upload document
- `GET /api/students/documents` - List documents
- `DELETE /api/students/documents/{id}` - Remove document

### Companies (Public)
- `GET /api/companies` - List verified companies (limited info)

### Applications
- `POST /api/applications` - Apply to companies (sends emails)
- `GET /api/applications` - Student's applications
- `GET /api/applications/{id}` - Application details

### Payments
- `POST /api/payments/initiate` - Initiate M-Pesa STK push
- `POST /api/payments/callback` - M-Pesa callback webhook
- `GET /api/payments/status/{id}` - Check payment status

### Admin
- `GET /api/admin/companies` - List all companies
- `POST /api/admin/companies` - Add company
- `PUT /api/admin/companies/{id}` - Update company
- `DELETE /api/admin/companies/{id}` - Delete company
- `GET /api/admin/applications` - View all applications
- `PUT /api/admin/applications/{id}/status` - Update application status
- `GET /api/admin/users` - List all users
- `PUT /api/admin/users/{id}/verify` - Verify user

## Email Template (Application)
```
Subject: Application for Industrial Attachment - {Student Name} ({Course})

Dear Hiring Manager,

I am writing to apply for an industrial attachment position at {Company Name}.

I am {Student Name}, a student pursuing {Course} at {Institution}. 
I am seeking a practical attachment opportunity to apply my academic knowledge 
in a professional environment.

My key skills include: {Skills}

{Bio}

Please find attached my CV, academic transcripts, and relevant certificates 
for your consideration.

I look forward to hearing from you.

Best regards,
{Student Name}
{Phone}
{Email}
```

## Key Workflow
1. Student registers -> fills profile -> uploads documents
2. Student browses companies -> selects and applies
3. System sends professional emails from student's identity
4. Admin/system tracks application status
5. On acceptance -> student notified but details hidden
6. Student pays success fee via M-Pesa
7. After payment confirmation -> full company details revealed
