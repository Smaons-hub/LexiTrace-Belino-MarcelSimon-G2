# LexiTrace

- **Deployment Link:** https://lexitrace.onrender.com/
- **GitHub repository:** https://github.com/Smaons-hub/LexiTrace-Belino-MarcelSimon-G2

> The site runs on Render's free tier, which puts the app to sleep after a period without visitors. The first page load after a pause can take about a minute while it wakes up; later pages load normally.

LexiTrace is a context-aware vocabulary lookup system for language learners. The long-term goal is to read the sentence a word appears in and give the definition that fits, instead of listing every meaning.

This repository holds four increments, built with Django templates on PostgreSQL (Supabase):

- **Increment 1, Accounts:** registration, login, role-based dashboards and profiles.
- **Increment 2, Personal Vault (core feature):** a private word notebook. A learner saves a word with its meaning, an example sentence and a personal memory trick, groups words with tags, marks favorites, and gets one of their own words back each day as a daily review.
- **Increment 3, Hardening:** validation and database integrity checks, custom error pages, accessibility fixes, atomic saves and a full automated test suite.
- **Increment 4, Deployment:** the live site on Render served by gunicorn, profile photos in Supabase Storage, production security settings (HTTPS redirect, secure cookies, HSTS), plus the requested UI consistency pass and a language level that grows with the learner's vault.

## Test accounts

These two accounts exist on the live site for testing and grading. Their passwords are throwaway test passwords used only for these accounts; no real credentials are stored in this repository.

| Username | Role | Password |
|---|---|---|
| DemoAdmin | Admin | `Password123!` |
| CoolSmith | Learner | `Smaon123!` |

The admin test account has the Admin role but is not staff, so it cannot open Django admin.

## Roles

There are two roles. New accounts are always Learners. Superusers get the Admin role automatically.

**A learner can:**

- add, view, edit and delete their own vault words
- tag words (up to 5 tags per word) and manage their own tags
- search, filter by tag or favorites, sort and page through their vault
- mark and unmark favorites from a card or from the word's page
- see a daily review word and a vault summary on their dashboard
- view and edit their own profile

A learner never sees another user's words, tags or searches. Another user's record returns a 404 page.

**An admin can:**

- see user statistics, the newest users and a vault overview on the admin dashboard
- review every learner's vault entries with the owner's username, and search them by word or owner
- delete an entry after a confirmation page (the owner's tags are kept)
- open Django admin to manage users, if the account is staff
- view and edit their own profile

An admin cannot create or edit vault entries, and gets a 403 page on the learner vault pages.

### Pages and access

| URL | Page | Anonymous | Learner | Admin |
|---|---|---|---|---|
| `/` | Home | Yes | Yes | Yes |
| `/register/`, `/login/` | Sign up, log in | Yes | Redirected to dashboard | Redirected to dashboard |
| `/logout/` | Log out (POST only) | No | Yes | Yes |
| `/dashboard/` | Sends you to your role's dashboard | Redirected to login | Yes | Yes |
| `/dashboard/learner/` | Learner dashboard | Redirected to login | Yes | 403 |
| `/dashboard/admin/` | Admin dashboard | Redirected to login | 403 | Yes |
| `/profile/`, `/profile/edit/` | Your profile | Redirected to login | Own profile | Own profile |
| `/vault/` | Vault list with search, filters and sorting | Redirected to login | Own words | 403 |
| `/vault/new/` | Add a word | Redirected to login | Yes | 403 |
| `/vault/<id>/`, `/vault/<id>/edit/`, `/vault/<id>/delete/` | View, edit, delete a word | Redirected to login | Own words, others 404 | 403 |
| `/vault/<id>/favorite/` | Favorite toggle (POST only) | Redirected to login | Own words, others 404 | 403 |
| `/vault/tags/`, `/vault/tags/<id>/delete/` | Manage and delete tags | Redirected to login | Own tags, others 404 | 403 |
| `/vault/admin/entries/` | Moderation list | Redirected to login | 403 | Yes |
| `/vault/admin/entries/<id>/`, `/vault/admin/entries/<id>/delete/` | Read-only entry, delete confirmation | Redirected to login | 403 | Yes |
| `/admin/` | Django admin | Redirected to admin login | No | Staff only |

## Features

**Personal Vault**

- **Create, view, edit and delete** words. Each word has a meaning, an optional example sentence, an optional memory anchor and a favorite flag. A word can be saved only once per learner, ignoring letter case.
- **Tags:** pick existing tags or type new ones separated by commas. Tag names are 2 to 30 characters, with letters, digits, spaces and hyphens. The same name in a different letter case reuses the existing tag. Tags can be deleted without deleting any word.
- **Search** by word, meaning, example or memory anchor.
- **Favorites:** a bookmark button on every card and on the word's page, plus a "Favorites only" filter.
- **Sorting:** newest first, oldest first, or word A to Z.
- **Pagination:** 10 words per page. Page links keep the search, filters and sort order.
- **Daily review:** the learner dashboard shows one word from the learner's own vault. It stays the same for the whole day and changes the next day.
- **Dashboards:** the learner dashboard shows vault counts and the three newest words. The admin dashboard shows user statistics, vault totals, words added in the last 7 days, and the five learners with the most words.
- **Admin moderation:** a searchable list of all entries, a read-only detail page, and delete with confirmation.

**Accounts**

- Registration with unique usernames and emails (case-insensitive) and Django's password validators.
- Passwords are stored as hashes through Django's built-in authentication.
- Login with username or email, and logout through a CSRF-protected form.
- Login-protected pages return you to the page you wanted after login. Unsafe external addresses are ignored.
- Profile page and edit form: name, email, contact number, profile photo (JPEG, PNG or WebP, up to 2 MB) and offline-download preference.
- Language level from vault progress: Beginner (0–24 words), Intermediate (25–99) and Advanced (100 or more), shown on the profile with a progress bar and on the learner dashboard.
- Recent searches on the dashboard. Searches are saved to your history; dictionary results are not available yet.

**Look and feel**

- A library theme with light and dark mode. It follows the system setting and remembers your choice.
- Friendly 400, 403, 404 and 500 pages, and a friendly page when a form has expired (CSRF failure).
- Layouts that work at phone width.

## Tech stack

- Python 3.12
- Django 6.1 with Django templates
- PostgreSQL on Supabase (through the Session pooler), with `psycopg2-binary`
- `python-decouple` for settings from `.env`
- Pillow for profile-photo validation
- WhiteNoise to serve the static files (CSS, JavaScript and images)
- gunicorn as the production web server on Render
- `django-storages` and `boto3` to store profile photos in Supabase Storage through its S3-compatible API
- Bootstrap 5.3 and Bootstrap Icons (CDN), and the Lora font (Google Fonts)

## Project structure

```
LexiTrace/
├── accounts/                 Accounts app
│   ├── backends.py           Username-or-email authentication backend
│   ├── decorators.py         role_required decorator
│   ├── forms.py              Register, login, profile and search forms
│   ├── models.py             Custom User model with roles, and SearchHistory
│   ├── services.py           Daily review, vault summary, language level and admin overview
│   ├── admin.py              User in Django admin
│   ├── urls.py               Account routes
│   ├── views.py              Home, auth, dashboards, search history and profile views
│   ├── migrations/
│   ├── templatetags/ui.py    add_class form filter
│   └── tests/                Account, dashboard, service, search history, error page, integrity, HTTP method and accessibility tests
├── vault/                    Personal Vault app
│   ├── forms.py              Entry form with tags
│   ├── models.py             VaultEntry, VaultTag and RemovalNotice
│   ├── urls.py               Vault, tag and moderation routes
│   ├── views.py              Learner vault views and admin moderation views
│   ├── migrations/
│   └── tests.py              Vault tests
├── config/                   Django project settings, root URLs, CSRF failure view and test runner
├── docs/
│   ├── erd.md                Entity relationship diagram and business rules
│   ├── LexiTrace-Belino-MarcelSimon-G2-PD2.pdf   PD2 completion report
│   ├── LexiTrace-Belino-MarcelSimon-G2-PD3.pdf   PD3 completion report
│   └── LexiTrace-Belino-MarcelSimon-G2-SRS.pdf   Final Software Requirements Specification
├── static/
│   ├── css/theme.css         Library theme, light and dark palettes
│   ├── js/theme.js           Theme toggle
│   └── img/                  Favicon and wallpaper pattern
├── templates/
│   ├── base.html             Shared layout, navigation and messages
│   ├── 400.html, 403.html, 404.html, 500.html, 403_csrf.html   Error pages
│   ├── partials/             Form fields, avatar, search panel, daily review card
│   ├── accounts/             Home, auth, dashboard and profile pages
│   └── vault/                Vault, tag and moderation pages
├── .env.example              Settings template (copy to .env)
├── .gitattributes            Forces LF line endings for shell scripts
├── .python-version           Python version used by Render
├── build.sh                  Render build script
├── manage.py
└── requirements.txt
```

## Setup on a new machine

The commands below are for Windows. Notes for macOS and Linux follow each step where they differ.

1. Clone the repository and open a terminal in its root folder.

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

   On macOS or Linux, use `source venv/bin/activate` instead.

3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your own `.env` from the example:

   ```bash
   copy .env.example .env
   ```

   On macOS or Linux, use `cp .env.example .env`.

   Open `.env` and fill in your values. For Supabase, copy the **Session pooler** connection details from your project's **Connect** panel into `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT`, and set `DB_SSLMODE=require`. Never commit `.env`; it is already in `.gitignore`.

   - `HTTPS_ONLY`: keep it `False` locally, because `runserver` speaks plain HTTP. On Render it is `True`, which turns on the HTTPS redirect, secure cookies and HSTS.
   - `STORAGE_BUCKET`, `STORAGE_ENDPOINT_URL`, `STORAGE_REGION`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY` and `STORAGE_PUBLIC_URL`: the Supabase Storage bucket and its S3 access key. When all six are set, profile photos are stored in the bucket. When any of them is empty, photos are saved to the local `media/` folder instead. `.env.example` explains where each value comes from.

5. Apply the migrations:

   ```bash
   python manage.py migrate
   ```

   Run this only against a database of your own. The project's shared Supabase database is also the production database, so its migrations are applied by the deploy (see [Deployment](#deployment)), never from a local machine.

6. Create an admin account. Superusers get the Admin role automatically:

   ```bash
   python manage.py createsuperuser
   ```

   Learner accounts are made through the **Create account** page.

7. Start the development server and open http://127.0.0.1:8000/:

   ```bash
   python manage.py runserver
   ```

## Running with DEBUG=False

`DEBUG=False` is the default in `.env.example`. With it, Django never shows its debug or traceback pages; visitors see the friendly 400, 403, 404 and 500 pages instead. Set `DEBUG=True` in your `.env` only while developing, when you want Django's detailed error pages.

No extra step is needed to run with `DEBUG=False`:

```bash
python manage.py runserver
```

- **Static files** (CSS, JavaScript and images) are served by WhiteNoise straight from the `static/` folder, so `collectstatic` is not needed. If you do run `python manage.py collectstatic`, the files are copied to `staticfiles/`, which is ignored by Git.
- **Media files** (uploaded profile photos) go to Supabase Storage when the six `STORAGE_*` variables are set, and their links point straight at the bucket. Without them, photos are saved to `media/` and served by Django, which is meant for local use only.

## Running the tests

Run the whole suite with one plain command, no extra flags:

```bash
python manage.py test
```

The tests use Django's `TestCase` and `SimpleTestCase`. They create their own users and rows and run against a separate test database on the same Supabase PostgreSQL server, never against your real data and never on SQLite. A full run of the 168 tests takes about 9 to 10 minutes, because every query goes over the network to Supabase.

**The test database is reused on purpose.** The project's test runner (`config/test_runner.py`) always keeps the test database and reuses it on the next run. The Supabase Session pooler can keep a connection open to the test database, which blocks Django from deleting it at the end of a run and makes the next plain run stop with "database already exists". Keeping it avoids that. The first run creates the test database; later runs print "Using existing test database" and only apply new migrations. Each test still runs inside its own transaction that is rolled back, so no test data is left behind.

**What the suite covers** (`vault/tests.py` and `accounts/tests/`):

- **Personal Vault:** create, edit, delete and favorite words; tags and the 5-tag limit; search, filters, sorting and pagination; tag management; admin moderation; the removal notice a learner gets when an admin removes a word (atomic removal, dismiss, and who may dismiss).
- **Access control:** login required, 403 for the wrong role, 404 for another user's words, tags, searches and notices, and CSRF protection.
- **Accounts:** registration, login and logout, profiles, contact-number and photo validation, and the atomic profile save that never leaves orphan photo files.
- **Search history:** saving, length limits, case-insensitive duplicates (including two identical searches at the same moment), the 20-search limit, and the delete and clear confirmations.
- **Database integrity:** every check and unique constraint rejects bad rows even when the forms are bypassed.
- **Error pages:** the custom 400, 404, 500 and expired-form (CSRF) pages with `DEBUG=False`.
- **HTTP methods:** PUT and DELETE get 405, HEAD works on read-only pages.
- **Performance and accessibility:** flat query counts on the vault list, the learner dashboard and the moderation list; live regions for messages, the Favorites toggle and the table roles.

Tests never touch the Supabase Storage bucket: the test runner always switches photo storage to a temporary local folder, which is removed afterwards, whatever is in `.env`.

## Testing on a phone on the same Wi-Fi

1. Find your PC's local IP address. On Windows, run `ipconfig` and read the **IPv4 Address** of your Wi-Fi adapter, for example `192.168.1.23`.

2. Add that address to `ALLOWED_HOSTS` in `.env`:

   ```
   ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.23
   ```

3. Start the server so other devices on the network can reach it:

   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```

4. If Windows asks whether to allow Python through the firewall, allow it for **Private networks**. If the phone still cannot connect, allow incoming connections on port 8000 for private networks in Windows Defender Firewall.

5. On the phone, connected to the same Wi-Fi, open `http://<PC-IP>:8000`, for example `http://192.168.1.23:8000`.

## Deployment

The live site at https://lexitrace.onrender.com/ was set up with these steps:

1. **Supabase Storage:** created a public bucket named `profile-photos` and an S3 access key for it under **Storage > S3 Configuration**.
2. **Render web service:** a native Python web service connected to this GitHub repository and deployed from the `main` branch, on the free instance type.
   - **Build Command:** `bash build.sh`
   - **Start Command:** `gunicorn config.wsgi:application`. gunicorn binds to the `PORT` that Render provides, so no extra flags are needed.
   - **Python version:** pinned by the `.python-version` file in the repository root.
3. **Environment variables**, set in Render's dashboard (names only; the values live only there and in each developer's own `.env`):
   - `SECRET_KEY`, `DEBUG` (`False`), `HTTPS_ONLY` (`True`)
   - `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, and optionally `DB_SSLMODE` (defaults to `require`) and `CONN_MAX_AGE` (defaults to 60)
   - `STORAGE_BUCKET`, `STORAGE_ENDPOINT_URL`, `STORAGE_REGION`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`, `STORAGE_PUBLIC_URL`
   - `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` are only needed for a custom domain. `PORT` and `RENDER_EXTERNAL_HOSTNAME` are set by Render itself, and the Render host is added to the allowed hosts and trusted origins automatically.

**What `build.sh` does on every deploy:** installs `requirements.txt`, runs `collectstatic` (WhiteNoise then serves the compressed files from `staticfiles/`), and runs `migrate`, so new migrations reach the database only through a deploy.

**Every merge into `main` redeploys the site.** Render rebuilds and restarts the service automatically.

## Branching workflow

- `main` is the stable branch and the one Render deploys. Nothing is committed to it directly.
- `develop` is the integration branch.
- Work branches are created from `develop`. They were named `fix/<issue>`, `hardening/<area>` or `test/<area>` during hardening (PD3), and `deploy/<task>` or `fix/<issue>` during deployment (PD4).
- Every work branch is merged into `develop` through a pull request.
- `develop` goes into `main` through a pull request: once per increment, and in PD4 once when going live and once at the end.
- Merged branches are kept, not deleted.
- **Exception:** pull requests #26 (`fix/ui-consistency`) and #27 (`fix/progress-language-level`) were merged into `main` by mistake instead of `develop`. `main` was then synced back into `develop` so both branches hold the same work again.

## Reports and documents

- [PD2 completion report](docs/LexiTrace-Belino-MarcelSimon-G2-PD2.pdf)
- [PD3 completion report](docs/LexiTrace-Belino-MarcelSimon-G2-PD3.pdf): the hardening work and the test results
- [Final Software Requirements Specification](docs/LexiTrace-Belino-MarcelSimon-G2-SRS.pdf)
- [Entity relationship diagram](docs/erd.md)

## Known limitations

- Contextual search is not built yet (ISS-05). The dashboard search only saves your searches.
- Local development uses the same Supabase database as production. Migrations must only reach that database through a deploy (`build.sh`), never through a local `python manage.py migrate`.
- The free Render instance sleeps when idle, so the first load after a pause takes about a minute.
- Email uses Django's console backend, because the app sends no email yet. Its `check --deploy` warning is silenced on purpose.
- The test suite takes about 9 to 10 minutes, because it runs against the remote Supabase database.

## Next increment ideas

- Renaming a tag.
- Contextual search: paste a sentence and get the meaning that fits.
- A mobile layout preview.
