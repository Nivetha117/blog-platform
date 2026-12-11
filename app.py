import os
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, jsonify, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
database_url = os.environ.get("DATABASE_URL", "sqlite:///blog_platform.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posts = db.relationship("Post", backref="author", lazy=True, cascade="all, delete-orphan")
    comments = db.relationship("Comment", backref="author", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    comments = db.relationship("Comment", backref="post", lazy=True, cascade="all, delete-orphan")


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)


def current_user():
    user_id = session.get("user_id")
    return db.session.get(User, user_id) if user_id else None


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.", "info")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template("index.html", posts=posts)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3:
            flash("Username must contain at least 3 characters.", "error")
        elif "@" not in email:
            flash("Enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
        elif User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email is already registered.", "error")
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            session["user_id"] = user.id
            flash("Account created successfully. Welcome!", "success")
            return redirect(url_for("index"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter((User.username == identity) | (User.email == identity.lower())).first()
        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            flash("You are now logged in.", "success")
            return redirect(request.args.get("next") or url_for("index"))
        flash("Incorrect username/email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/post/new", methods=["GET", "POST"])
@login_required
def create_post():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content:
            flash("Both title and content are required.", "error")
        else:
            post = Post(title=title, content=content, user_id=current_user().id)
            db.session.add(post)
            db.session.commit()
            flash("Your post has been published.", "success")
            return redirect(url_for("post_detail", post_id=post.id))
    return render_template("post_form.html", post=None)


@app.route("/post/<int:post_id>")
def post_detail(post_id):
    post = db.get_or_404(Post, post_id)
    comments = Comment.query.filter_by(post_id=post.id).order_by(Comment.created_at.asc()).all()
    return render_template("post_detail.html", post=post, comments=comments)


@app.route("/post/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = db.get_or_404(Post, post_id)
    if post.user_id != current_user().id:
        abort(403)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        if not title or not content:
            flash("Both title and content are required.", "error")
        else:
            post.title, post.content = title, content
            db.session.commit()
            flash("Post updated.", "success")
            return redirect(url_for("post_detail", post_id=post.id))
    return render_template("post_form.html", post=post)


@app.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id):
    post = db.get_or_404(Post, post_id)
    if post.user_id != current_user().id:
        abort(403)
    db.session.delete(post)
    db.session.commit()
    flash("Post deleted.", "success")
    return redirect(url_for("index"))


@app.route("/post/<int:post_id>/comment", methods=["POST"])
@login_required
def add_comment(post_id):
    post = db.get_or_404(Post, post_id)
    content = request.form.get("content", "").strip()
    if content:
        db.session.add(Comment(content=content[:1000], user_id=current_user().id, post_id=post.id))
        db.session.commit()
        flash("Comment added.", "success")
    else:
        flash("Comment cannot be empty.", "error")
    return redirect(url_for("post_detail", post_id=post.id) + "#comments")


@app.route("/comment/<int:comment_id>/delete", methods=["POST"])
@login_required
def delete_comment(comment_id):
    comment = db.get_or_404(Comment, comment_id)
    if comment.user_id != current_user().id and comment.post.user_id != current_user().id:
        abort(403)
    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()
    flash("Comment deleted.", "success")
    return redirect(url_for("post_detail", post_id=post_id) + "#comments")


# RESTful JSON API
@app.get("/api/posts")
def api_posts():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return jsonify([serialize_post(p) for p in posts])


@app.get("/api/posts/<int:post_id>")
def api_post_detail(post_id):
    post = db.get_or_404(Post, post_id)
    data = serialize_post(post)
    data["comments"] = [serialize_comment(c) for c in post.comments]
    return jsonify(data)


@app.post("/api/posts")
@login_required
def api_create_post():
    data = request.get_json(silent=True) or {}
    title, content = str(data.get("title", "")).strip(), str(data.get("content", "")).strip()
    if not title or not content:
        return jsonify(error="title and content are required"), 400
    post = Post(title=title, content=content, user_id=current_user().id)
    db.session.add(post)
    db.session.commit()
    return jsonify(serialize_post(post)), 201


@app.put("/api/posts/<int:post_id>")
@login_required
def api_update_post(post_id):
    post = db.get_or_404(Post, post_id)
    if post.user_id != current_user().id:
        return jsonify(error="forbidden"), 403
    data = request.get_json(silent=True) or {}
    post.title = str(data.get("title", post.title)).strip()
    post.content = str(data.get("content", post.content)).strip()
    if not post.title or not post.content:
        return jsonify(error="title and content cannot be empty"), 400
    db.session.commit()
    return jsonify(serialize_post(post))


@app.delete("/api/posts/<int:post_id>")
@login_required
def api_delete_post(post_id):
    post = db.get_or_404(Post, post_id)
    if post.user_id != current_user().id:
        return jsonify(error="forbidden"), 403
    db.session.delete(post)
    db.session.commit()
    return jsonify(message="Post deleted")


@app.post("/api/posts/<int:post_id>/comments")
@login_required
def api_add_comment(post_id):
    post = db.get_or_404(Post, post_id)
    data = request.get_json(silent=True) or {}
    content = str(data.get("content", "")).strip()
    if not content:
        return jsonify(error="content is required"), 400
    comment = Comment(content=content[:1000], user_id=current_user().id, post_id=post.id)
    db.session.add(comment)
    db.session.commit()
    return jsonify(serialize_comment(comment)), 201


def serialize_post(post):
    return {"id": post.id, "title": post.title, "content": post.content,
            "author": post.author.username, "created_at": post.created_at.isoformat()}


def serialize_comment(comment):
    return {"id": comment.id, "content": comment.content,
            "author": comment.author.username, "created_at": comment.created_at.isoformat()}


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to perform this action."), 403


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The page or post could not be found."), 404


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=os.environ.get("FLASK_DEBUG") == "1")
