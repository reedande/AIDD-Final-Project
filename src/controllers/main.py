"""
Main Blueprint
Handles public routes (homepage, about, etc.)
"""
from flask import Blueprint, render_template

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Homepage."""
    return render_template('index.html')


@main_bp.route('/dashboard')
def dashboard():
    """User dashboard (redirects to index for now)."""
    return render_template('index.html')


@main_bp.route('/about')
def about():
    """About page."""
    return render_template('index.html')
