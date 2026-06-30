import os
from flask import Flask, flash, redirect, render_template, request, session
from flask_admin import Admin, AdminIndexView
from flask_admin.contrib.sqla import ModelView
from flask_session import Session as FlaskSession
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.orm import Session as SQLAlchemySession
from werkzeug.security import generate_password_hash, check_password_hash


from db import engine, Base, User, Post, Comment
from helpers import login_required, is_valid_email

# Configure application
app = Flask(__name__)
load_dotenv()
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY")
csrf = CSRFProtect(app)
limiter = Limiter(key_func=lambda: request.remote_addr, app=app)

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
FlaskSession(app)

# Configure admin panel home page (Unauthorized user must not enter)
class CustomAdminIndexView(AdminIndexView):
    # Only allows admins to enter the admin panel
    def is_accessible(self):
        if session.get('is_admin'):
            return 'user_id' in session
        return False

    def inaccessible_callback(self, name, **kwargs):
        flash("Error 401: You tried to access a protected page without permission.")
        return redirect("/")
    
# Configure columns and filters that will show up in admin panel regarding the 'Users' table
class UserModelView(ModelView):
    # Columns visible on the list (READ)
    column_list = ['id', 'username', 'email', 'is_admin', 'created_at']
    # Columns not visible on the list
    column_exclude_list = ['password_hash']
    # Columns that you can filter in the panel
    column_filters = ['username', 'email', 'created_at']
    # Labels for the columns in the panel (instead of createad_at, it will show up as Creation Date)
    column_labels = {
        'username': 'Username',
        'email': 'Email',
        'is_admin': 'Admin',
        'created_at': 'Creation Date'
    }
    # ModelView description
    name = 'User'
    name_plural = 'Users'

    # Only lets the user enter the admin panel (Users table section) if they are admins
    def is_accessible(self):
        if session.get('is_admin'):
            return 'user_id' in session
        return False
    
    # Kicks user out if they aren't an admin and try to access the admin panel (Users table section)
    def inaccessible_callback(self, name, **kwargs):
        return redirect("/")
    
class PostModelView(ModelView):
    # Columns visible on the list (READ)
    column_list = ['id', 'title', 'content', 'author_id', 'created_at', 'updated_at']
    # Columns that you can filter in the panel
    column_filters = ['title', 'author_id', 'created_at', 'updated_at']
    # Labels for the columns in the panel
    column_labels = {
        'title': 'Title',
        'content': 'Content',
        'author_id': 'Author',
        'created_at': 'Creation Date',
        'updated_at': 'Last Updated'
    }

    # ModelView description
    name = 'Post'
    name_plural = 'Posts'

    # Only lets the user enter the admin panel (Users table section) if they are admins
    def is_accessible(self):
        if session.get('is_admin'):
            return 'user_id' in session
        return False
    
    # Kicks user out if they aren't an admin and try to access the admin panel (Users table section)
    def inaccessible_callback(self, name, **kwargs):
        return redirect("/")
    
class CommentModelView(ModelView):
    # Columns visible on the list (READ)
    column_list = ['id', 'post_id', 'author_id', 'content', 'created_at']
    # Columns that you can filter in the panel
    column_filters = ['id', 'post_id', 'author_id', 'created_at']
    # Labels for the columns in the panel
    column_labels = {
        'post_id': 'Origin Post ID',
        'author_id': 'Author',
        'created_at': 'Creation Date'
    }

    # ModelView description
    name = 'Comment'
    name_plural = 'Comments'

    # Only lets the user enter the admin panel (Users table section) if they are admins
    def is_accessible(self):
        if session.get('is_admin'):
            return 'user_id' in session
        return False
    
    # Kicks user out if they aren't an admin and try to access the admin panel (Users table section)
    def inaccessible_callback(self, name, **kwargs):
        return redirect("/")

# Configure Admin Panel with the AdminIndexView 
admin = Admin(app, name='BloggersAPI Admin', index_view=CustomAdminIndexView())
admin.add_view(UserModelView(User, SQLAlchemySession(engine)))
admin.add_view(PostModelView(Post, SQLAlchemySession(engine)))
admin.add_view(CommentModelView(Comment, SQLAlchemySession(engine)))

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response

@app.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def register():
    if request.method == "POST":
        # Get user input
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")

        # Input data validation
        if not username or not email or not password:
            flash("Required information is missing. Please answer all fields.")
            return redirect("/register")
        if not is_valid_email(email):
            flash("Please insert a valid email.")
            return redirect("/register")
        
        # Hash password for security
        hashed_pass = generate_password_hash(password)

        # Check if username and email is already registered in the db
        with engine.connect() as conn:
            query = conn.execute(text("SELECT * FROM users WHERE username = :username OR email = :email"), 
                               {"username": username, "email": email})
            existing_user_row = query.fetchone()
            if existing_user_row:
                existing_user = dict(existing_user_row._mapping)
                flash("Username and/or email is already in use.")
                return redirect("/register")
            else:
                conn.execute(text("INSERT INTO users (username, email, password_hash) VALUES (:username, :email, :password_hash)"), 
                           {"username": username, "email": email, "password_hash": hashed_pass})
                conn.commit()
        flash("User successfully registered. Please log in.")
        return redirect("/login")
    else:
        return render_template("register.html")
    
@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    if request.method == "POST":
        # Get user input
        username = request.form.get("username")
        password = request.form.get("password")

        # Input data validation
        if not username:
            flash("Username is required.")
            return render_template("login.html")

        if not password:
            flash("Password is required.")
            return render_template("login.html")
        
        # Verify if username exists
        with engine.connect() as conn:
            query = conn.execute(text("SELECT * FROM users WHERE username = :username"), 
                               {"username": username})
            user = query.fetchone()

            # Turn query results from tuple to dict (so it access info by name)
            if user:
                user = dict(user._mapping)

                # Check if user exists and password is correct
                if not check_password_hash(user['password_hash'], password):
                    flash("Invalid password.")
                    return render_template("login.html")
            else:
                # If not user, then return
                flash("Invalid username or user doesn't exist.")
                return render_template("login.html")
        
        # If all well, log user in
        session.clear()
        session["user_id"] = user["id"]
        session["is_admin"] = user["is_admin"]
        return redirect("/")
    else:
        return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect("/login")

@app.route("/")
@login_required
def index():
    # Get user credentials
    user_id = session["user_id"]
    
    with engine.connect() as conn:
        # Get username
        user_query = conn.execute(text("SELECT username FROM users WHERE id = :id"), {"id": user_id})
        user_row = user_query.fetchone()
        username = dict(user_row._mapping)["username"] if user_row else "User"
        
        # Get user post count
        posts_count_query = conn.execute(text("SELECT COUNT(*) as count FROM posts WHERE author_id = :id"), {"id": user_id})
        posts_count = dict(posts_count_query.fetchone()._mapping)["count"]
        
        # Get latest post by user
        latest_post_query = conn.execute(text("""
            SELECT id, title, content, created_at 
            FROM posts 
            WHERE author_id = :id 
            ORDER BY created_at DESC 
            LIMIT 1
        """), {"id": user_id})
        latest_post_row = latest_post_query.fetchone()
        latest_post = dict(latest_post_row._mapping) if latest_post_row else None
        
        # Get total comments by user
        comments_count_query = conn.execute(text("SELECT COUNT(*) as count FROM comments WHERE author_id = :id"), {"id": user_id})
        comments_count = dict(comments_count_query.fetchone()._mapping)["count"]
    
    # Return to be displayed at page
    return render_template("index.html", 
                         username=username,
                         user_post_count=posts_count,
                         latest_post=latest_post,
                         total_comments=comments_count)

@app.route("/posts")
def posts():
    sort = request.args.get('sort', 'newest')  # Gets URL parameter
    
    with engine.connect() as conn:
        if sort == 'oldest':
            query = conn.execute(text("""
                SELECT posts.id, posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username 
                FROM posts 
                JOIN users ON posts.author_id = users.id 
                ORDER BY posts.created_at ASC
            """))
        else:  # newest (default)
            query = conn.execute(text("""
                SELECT posts.id, posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username 
                FROM posts 
                JOIN users ON posts.author_id = users.id 
                ORDER BY posts.created_at DESC
            """))
        
        posts_rows = query.fetchall()
        posts = [dict(row._mapping) for row in posts_rows]

    return render_template("posts/list.html", posts=posts)

@app.route("/posts/<int:id>")
def post_info(id):
    # Connect
    with engine.connect() as conn:
        # Search all details of a post
        query = conn.execute(text("SELECT posts.id, posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username FROM posts JOIN users ON posts.author_id = users.id WHERE posts.id = :id"), {"id": id})
        post_row = query.fetchone()
        
        # Check if post exists
        if not post_row:
            flash("Post not found.")
            return redirect("/posts")
        
        # Turn query results from tuple to dict (so it access info by name)
        post = dict(post_row._mapping)

        # If it exists, get all comments on this post
        query = conn.execute(text("SELECT comments.id, comments.post_id, comments.author_id, comments.content, comments.created_at, "
        "posts.title AS post_title, users.username AS commentator_username FROM comments JOIN users ON comments.author_id = users.id JOIN posts ON comments.post_id = posts.id WHERE comments.post_id = :id"), {"id": id})
        comments_rows = query.fetchall()

        # Turn query results from tuple to dict (so it access info by name)
        comments = [dict(row._mapping) for row in comments_rows]

        # Return data to be displayed at page
        return render_template("posts/detail.html", post=post, comments=comments)
    
@app.route("/posts/create", methods=["GET", "POST"])
@limiter.limit("5 per minute")
@login_required
def create_post():
    if request.method == "POST":
        # Get user input
        title = request.form.get("title")
        content = request.form.get("content")
        author_id = session["user_id"]

        # Validate if there is input
        if not title or not content:
            flash("Post must have a title and content.")
            return redirect("/posts/create")
        # Connect
        with engine.connect() as conn:
            # Add post to db and commit
            conn.execute(text("INSERT INTO posts (title, content, author_id) VALUES (:title, :content, :author_id)"), {"title": title, "content": content, "author_id": author_id})
            conn.commit()
        # Flash + redirect
        flash("Post successfully posted!")
        return redirect("/posts")
    else:
        return render_template("/posts/create.html")
    
@app.route("/posts/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(id):
    if request.method == "POST":
        # Get user input and credentials
        title = request.form.get("title")
        content = request.form.get("content")
        user = session["user_id"]
        admin_user = session["is_admin"]

        # Validate if there is input
        if not title or not content:
            flash("Post must have a title and content.")
            return redirect("/posts/create")
        
        # Connect to db
        with engine.connect() as conn:
            # Search for the post of id "id"
            query = conn.execute(text("SELECT posts.id, posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username FROM posts JOIN users ON posts.author_id = users.id WHERE posts.id = :id"), {"id": id})
            post_row = query.fetchone()

            # Check if post exists
            if not post_row:
                flash("Post not found or doesn't exist.")
                return redirect("/posts")
            
            #  Turn query results from tuple to dict (so it access info by name)
            post = dict(post_row._mapping)

            # Verify if the current user is the author of the posts or a admin
            if post['author_id'] != user and not admin_user:
                flash("You don't have permission to edit this post.")
                return redirect("/")
            
            # UPDATE post info
            conn.execute(text("UPDATE posts SET title = :title, content = :content WHERE id = :id"), {"title": title, "content": content, "id": id})
            conn.commit()

        # Flash + redirect
        flash("Post has been successfully edited!")
        return redirect("/posts")

    else:
        # Connect
        with engine.connect() as conn:
            # Search post with JOIN (for author name)
            query = conn.execute(text("SELECT posts.id, posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username FROM posts JOIN users ON posts.author_id = users.id WHERE posts.id = :id"), {"id": id})
            post_row = query.fetchone()

            # Check if post exists
            if not post_row:
                flash("Post not found and doesn't exist.")
                return redirect("/posts")

            # Turn query results from tuple to dict (so it access info by name)
            post = dict(post_row._mapping)

        # Return post info to be displayed at page
        return render_template("posts/edit.html", post=post)
    
@app.route("/posts/<int:id>/delete", methods=["POST"])
@login_required
def delete_post(id):
    # Get credentials from the current logged in user
    user = session["user_id"]
    admin_user = session["is_admin"]

    # Connect to db
    with engine.connect() as conn:
        # Search for the post of id "id"
        query = conn.execute(text("SELECT * FROM posts WHERE id = :id"), {"id": id})
        post_row = query.fetchone()

        # Check if post exists
        if not post_row:
            flash("Post not found or doesn't exist.")
            return redirect("/posts")
        
        # Turn query results from tuple to dict (so it access info by name)
        post = dict(post_row._mapping)

        # Verify if the current user is the author of the posts or a admin
        if post['author_id'] != user and not admin_user:
            flash("You don't have permission to delete this post.")
            return redirect("/")
        
        # DELETE post
        conn.execute(text("DELETE FROM posts WHERE id = :id"), {"id": id})
        conn.commit()
    
    # Flash + redirect
    flash("Post has been successfully deleted.")
    return redirect("/posts")

@app.route("/posts/<int:id>/comment", methods=["POST"])
@limiter.limit("10 per minute")
@login_required
def add_comment(id):
    # Get user input and credentials
    user = session["user_id"]
    content = request.form.get("content")

    # Validate input
    if not content:
        flash("Comment can't be empty.")
        return redirect(f"/posts/{id}")
    
    # Connect to db
    with engine.connect() as conn:
        # Add comment to db
        conn.execute(text("INSERT INTO comments (post_id, author_id, content) VALUES (:post_id, :author_id, :content)"), {"post_id": id, "author_id": user, "content": content})
        conn.commit()

    # Flash + redirect
    flash("Comment successfully added!")
    return redirect(f"/posts/{id}")

@app.route("/comments/<int:id>/delete", methods=["POST"])
@login_required
def delete_comment(id):
    # Get user credentials
    user = session["user_id"]
    admin_user = session["is_admin"]

    # Connect to db
    with engine.connect() as conn:
        query = conn.execute(text("SELECT * FROM comments WHERE id = :id"), {"id": id})
        comment_row = query.fetchone()

        # Check if comment exists, if not, say no
        if not comment_row:
            flash("Comment not found or doesn't exist.")
            return redirect(f"/posts/{id}")
        
        # Turn query results from tuple to dict (so it access info by name)
        comment = dict(comment_row._mapping)

        # Check if the current logged user is the author of the comment or an admin, if not, say no
        if comment['author_id'] != user and not admin_user:
            flash("You don't have permission to delete this comment.")
            return redirect(f"/posts/{id}")
        
        # Get post_id to redirect later
        post_id = comment['post_id']
        
        # If all well, delete comment
        conn.execute(text("DELETE FROM comments WHERE id = :id"), {"id": id})
        conn.commit()
    
    # Flash + redirect
    flash("Comment successfully deleted.")
    return redirect(f"/posts/{post_id}")

@app.errorhandler(404)
def page_not_found(error):
    return render_template("/errors/404.html"), 404

@app.errorhandler(500)
def internal_server_error(error):
    return render_template("/errors/500.html"), 500

@app.errorhandler(429)
def too_many_requests(error):
    return render_template("/errors/429.html"), 429