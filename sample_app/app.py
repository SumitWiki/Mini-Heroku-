from flask import Flask

app = Flask(__name__)


@app.route('/')
def index():
    return '<h1>Sample App</h1><p>This is a demo app for Mini Heroku.</p>'


@app.route('/health')
def health():
    return {'status': 'ok'}
