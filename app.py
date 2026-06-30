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

# Admin configure is to be under this comment

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response

@app.route("/register", methods=["GET", "POST"])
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
            existing_user = query.fetchone()
            if existing_user:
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
@limiter.limit("3 per minute")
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
        
        # Check if user exists and password is correct
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid username and/or password.")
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

@app.route("/posts")
@login_required
def posts():
    # Connect
    with engine.connect() as conn:
        query = conn.execute(text("SELECT posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username FROM posts JOIN users ON posts.author_id = users.id"))
        posts = query.fetchall()
    # Return to be displayed at page
    return render_template("posts/list.html", posts=posts)

@app.route("/posts/<int:id>")
@login_required # Decide if not registered users can see posts of not in this case
def post_info(id):
    # Connect
    with engine.connect() as conn:
        # Search all details of a post
        query = conn.execute(text("SELECT posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username FROM posts JOIN users ON posts.author_id = users.id WHERE posts.id = :id"), {"id": id})
        post = query.fetchone()
        
        # Check if post exists
        if not post:
            flash("Post not found.")
            return redirect("/posts")
        # If it exists, get all comments on this post
        query = conn.execute(text("SELECT comments.post_id, comments.author_id, comments.content, comments.created_at, "
        "posts.title AS post_title, users.username AS commentator_username FROM comments JOIN users ON comments.author_id = users.id JOIN posts ON comments.post_id = posts.id WHERE comments.post_id = :id"), {"id": id})
        comments = query.fetchall()

        # Return data to be displayed at page
        return render_template("posts/detail.html", post=post, comments=comments)
    
@app.route("/posts/create", methods=["GET", "POST"])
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
            query = conn.execute(text("SELECT posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username FROM posts JOIN users ON posts.author_id = users.id WHERE posts.id = :id"), {"id": id})
            post = query.fetchone()

            # Check if post exists
            if not post:
                flash("Post not found or doesn't exist.")
                return redirect("/posts")
            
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
            query = conn.execute(text("SELECT posts.title, posts.content, posts.author_id, posts.created_at, posts.updated_at, users.username AS poster_username FROM posts JOIN users ON posts.author_id = users.id WHERE posts.id = :id"), {"id": id})
            post = query.fetchone()

            # Check if post exists
            if not post:
                flash("Post not found and doesn't exist.")
                return redirect("/posts")
            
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
        post = query.fetchone()

        # Check if post exists
        if not post:
            flash("Post not found or doesn't exist.")
            return redirect("/posts")
        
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
@login_required
def add_comment(id):
    # Get user input and credentials
    user = session["user_id"]
    content = request.form.get("content")

    # Validate input
    if not content:
        flash("Comment can't be empty.")
        return redirect(f"/posts/{id}/comment")
    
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
        comment = query.fetchone()

        # Check if comment exists, if not, say no
        if not comment:
            flash("Comment not found or doesn't exist.")
            return redirect(f"/posts/{id}")
        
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