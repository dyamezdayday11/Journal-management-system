from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "journal_secret_key"

# Temporary in-memory storage
users = {}  # username: password
journals = []

@app.route('/')
def home():
    username = session.get("username")
    return render_template("index.html", username=username, journals=journals)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username in users and users[username] == password:
            session['username'] = username
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username in users:
            return render_template('signup.html', error="Username already exists")
        users[username] = password
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('home'))
@app.route('/journal')
def journal():
    return render_template('journal.html')
@app.route('/profile')
def profile():
    return render_template('profile.html')
@app.route('/view')
def view():
    return render_template('view.html')
@app.route('/contact')
def contact():
    return render_template('contact.html')
@app.route('/about')
def about():
    return render_template('about.html')
@app.route('/homepage')
def homepage():
    return render_template('homepage.html')

if __name__ == '__main__':
    app.run(debug=True)
