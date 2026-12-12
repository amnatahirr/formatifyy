# Demo accounts

These accounts are created automatically on a fresh database (first start of the
backend, or when loading `database/schema_and_seed.sql`). They are **demo data
only** — no real users are included in the submission.

**Organization code** (asked on the login screen): `COMSATS-LHR`

| Role | Email | Password |
|---|---|---|
| Admin | `admin@comsats.edu.pk` | `admin123` |
| Student | `student@comsats.edu.pk` | `student123` |
| Supervisor | `supervisor@comsats.edu.pk` | `supervisor123` |

### Super Admin panel (manage organizations)
On the login screen, tap the **Formatify logo 5 times quickly** to open the
Super Admin panel. The key is the `SUPER_ADMIN_KEY` value in `backend/.env`
(default from `.env.example`: `super_secret_master_key_here`).

New students can also sign up from the login screen after entering the
organization code.

> For a real deployment, change these passwords and set new `JWT_SECRET` and
> `SUPER_ADMIN_KEY` values in `backend/.env`.
