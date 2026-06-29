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
