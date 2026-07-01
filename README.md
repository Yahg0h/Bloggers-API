# BloggersAPI
 
A simple blog platform built with Flask, MySQL, and SQLAlchemy Core. Features user authentication, post and comment management, role-based access control, and an admin panel powered by Flask-Admin.
 
---
 
## About
 
BloggersAPI is a full-stack blog application where users can register, write posts, comment on others' posts, and manage their own content. Administrators have access to a dedicated admin panel to manage users, posts, and comments.
 
This project was built as a learning exercise focused on:
- Flask backend development
- Raw SQL with SQLAlchemy Core (`text()`)
- Role-based access control (`is_admin`)
- Flask-Admin integration with minimal ORM
- Real password hashing with Werkzeug
- CSRF protection and rate limiting
---
 
## Features
 
- **User Authentication** — Register, login, and logout with hashed passwords
- **Posts** — Create, read, update, and delete blog posts
- **Comments** — Add and delete comments on posts
- **Permissions** — Users can only edit/delete their own content; admins can manage everything
- **Admin Panel** — Role-restricted panel at `/admin` for managing users, posts, and comments
- **Rate Limiting** — Login and post creation routes are rate-limited
- **CSRF Protection** — All forms are CSRF-protected via Flask-WTF
- **Error Pages** — Custom 404, 429, and 500 error pages
- **Sorting** — Posts can be sorted by newest or oldest
---
 
## Tech Stack
 
| Layer | Technology |
|-------|-----------|
| Backend | Python, Flask |
| Database | MySQL |
| ORM | SQLAlchemy Core (`text()`) — raw SQL |
| Admin Panel | Flask-Admin (minimal ORM for model definitions only) |
| Authentication | Flask-Session + Werkzeug password hashing |
| Security | Flask-WTF (CSRF), Flask-Limiter (rate limiting) |
| Frontend | HTML, Jinja2, Bootstrap 5, Bootstrap Icons |
 
---
 
## Project Structure
 
```
BloggersAPI/
├── app.py                  # Main application — all routes
├── db.py                   # SQLAlchemy engine + ORM model classes (for Flask-Admin)
├── helpers.py              # login_required decorator + email validation
├── schema.sql              # Database schema (versioned)
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (not committed, you must create it)
├── .gitignore
├── static/
│   ├── css/
│   │   └── style.css       # Custom styles
│   └── js/
│       └── main.js         # Unused in this project (feel free to add to it)
└── templates/
    ├── base.html           # Base template (navbar, flash messages, footer)
    ├── index.html          # Dashboard (welcome, stats, latest post)
    ├── login.html
    ├── register.html
    ├── posts/
    │   ├── list.html       # All posts with sort filter
    │   ├── detail.html     # Post detail + comments
    │   ├── create.html     # Create post form
    │   └── edit.html       # Edit post form + danger zone
    └── errors/
        ├── 404.html
        ├── 429.html
        └── 500.html
```
 
---
 
## Database Schema
 
```sql
users (id, username, email, password_hash, is_admin, created_at)
posts (id, title, content, author_id → users.id, created_at, updated_at)
comments (id, post_id → posts.id, author_id → users.id, content, created_at)
```
 
Foreign keys use `ON DELETE CASCADE` — deleting a user removes their posts and comments; deleting a post removes its comments.
 
---
 
## Setup & Installation
 
### Prerequisites
- Python 3.10+
- MySQL server running locally
- phpMyAdmin (optional, for DB management)
### 1. Clone the repository
 
```bash
git clone https://github.com/your-username/BloggersAPI.git
cd BloggersAPI
```
 
### 2. Create and activate a virtual environment
 
```bash
python -m venv venv
 
# Windows
venv\Scripts\activate
 
# macOS/Linux
source venv/bin/activate
```
 
### 3. Install dependencies
 
```bash
pip install -r requirements.txt
```
 
### 4. Set up the database
 
Create a MySQL database and run the schema:
 
```bash
mysql -u root -p
```
 
```sql
CREATE DATABASE blog_db;
CREATE USER 'blog_admin'@'localhost' IDENTIFIED BY 'YourPassword';
GRANT ALL PRIVILEGES ON blog_db.* TO 'blog_admin'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```
 
```bash
mysql -u blog_admin -p blog_db < schema.sql
```
 
### 5. Configure environment variables
 
Create a `.env` file in the project root:
 
```env
FLASK_SECRET_KEY=your_secret_key_here
DB_HOST=localhost
DB_USER=blog_admin
DB_PASSWORD=YourPassword
DB_NAME=blog_db
```
 
### 6. Run the application
 
```bash
python -m flask run --debug
```
 
Visit `http://127.0.0.1:5000`
 
---
 
## Creating an Admin User
 
After registering a user normally, promote them to admin via MySQL:
 
```sql
UPDATE users SET is_admin = 1 WHERE username = 'your_username';
```
 
Then log out and back in. The Admin Panel link will appear in the navbar.
 
---
 
## Routes
 
| Method | Route | Description | Auth Required |
|--------|-------|-------------|---------------|
| GET/POST | `/register` | Register a new user | No |
| GET/POST | `/login` | Log in | No |
| GET | `/logout` | Log out | Yes |
| GET | `/` | Dashboard | Yes |
| GET | `/posts` | List all posts | No |
| GET | `/posts/<id>` | Post detail + comments | No |
| GET/POST | `/posts/create` | Create a new post | Yes |
| GET/POST | `/posts/<id>/edit` | Edit a post (author or admin) | Yes |
| POST | `/posts/<id>/delete` | Delete a post (author or admin) | Yes |
| POST | `/posts/<id>/comment` | Add a comment | Yes |
| POST | `/comments/<id>/delete` | Delete a comment (author or admin) | Yes |
| GET | `/admin` | Admin panel (admin only) | Admin |
 
---
 
## Security
 
- Passwords are hashed using `werkzeug.security.generate_password_hash`
- All forms are protected against CSRF attacks via Flask-WTF
- All SQL queries use parameterized statements (`:param` syntax) — no string concatenation
- Login is rate-limited to 5 attempts per minute
- Post creation and commenting are rate-limited
- Admin panel is restricted to users with `is_admin = True`
- Sessions are server-side (filesystem) via Flask-Session
---
 
## License
 
MIT License — free to use and modify. See LICENSE file for more details.

---

## Author

Made by [Yahg0h](https://github.com/Yahg0h) (that's me!). Hope you guys enjoy.
