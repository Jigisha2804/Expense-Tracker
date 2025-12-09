import sqlite3
import io
import base64
import csv
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, redirect, url_for, send_file, Response
from datetime import datetime

app = Flask(__name__)

#Function to initialize the SQLite database#
def init_db():
    with sqlite3.connect("database.db") as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS expenses
                     (id INTEGER PRIMARY KEY,
                      amount REAL,
                      category TEXT,
                      description TEXT,
                      date TEXT)''')
        conn.commit()

# Route to display homepage
@app.route("/")
def index():
    return render_template("index.html")

# Route to add new expense
@app.route("/add", methods=["POST"])
def add_expense():
    amount = float(request.form["amount"])
    category = request.form["category"]
    description = request.form["description"]
    date = datetime.now().strftime("%Y-%m-%d")

    with sqlite3.connect("database.db") as conn:
        conn.execute("INSERT INTO expenses (amount, category, description, date) VALUES (?, ?, ?, ?)",
                     (amount, category, description, date))
        conn.commit()

    return redirect(url_for("index"))



# Route to view history
@app.route('/history', methods=['GET', 'POST'])
def history():
    start_date = request.form.get('start_date')
    end_date = request.form.get('end_date')

    query = "SELECT * FROM expenses"
    params = []

    if start_date and end_date:
        query += " WHERE date BETWEEN ? AND ?"
        params = [start_date, end_date]

        search = request.form.get('search')
        query = "SELECT * FROM expenses"
        params = []

        if search:
            query += " WHERE category LIKE ? OR description LIKE ?"
            params = [f'%{search}%', f'%{search}%']

    with sqlite3.connect("database.db") as conn:
        expenses = conn.execute("SELECT * FROM expenses ORDER BY date DESC").fetchall()
    return render_template("history.html", expenses=expenses)


# Route to show dashboard
@app.route("/dashboard")
def dashboard():
    with sqlite3.connect("database.db") as conn:
        total = conn.execute("SELECT SUM(amount) FROM expenses").fetchone()[0] or 0
        max_expense = conn.execute("SELECT MAX(amount) FROM expenses").fetchone()[0]
        avg_expense = conn.execute("SELECT AVG(amount) FROM expenses").fetchone()[0]
        by_category = conn.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category").fetchall()
        plot_data = plot_png()
    return render_template("dashboard.html", total=total, by_category=by_category, plot_data=plot_data, max_expense=max_expense, avg_expense=avg_expense)

#Route to Matplotlib #
@app.route('/plot.png')
def plot_png():
    with sqlite3.connect('database.db') as conn:
        # Fetch data grouped by category
        data = conn.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category").fetchall()

    # Extract categories and amounts
    categories = [row[0] for row in data]
    amounts = [row[1] for row in data]

    # Create a pie chart
    plt.figure(figsize=(6,6))
    plt.pie(amounts, labels=categories, autopct='%1.1f%%', startangle=140)
    plt.title("Expense Distribution by Category")

    # Save the plot to a bytes buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    plt.close()  # Close the plot to free memory

    # Encode the image to a base64 string
    return base64.b64encode(buf.getvalue()).decode('utf8')

@app.route('/chart')
def chart():
    # Fetch category data
    with sqlite3.connect('database.db') as conn:
        categories = conn.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category").fetchall()

    labels = [row[0] for row in categories]
    sizes = [row[1] for row in categories]

    # Create a pie chart
    plt.figure(figsize=(6, 6))
    colors = ['#FFC1C1', '#A7D8DE', '#FFDFDF', '#8FC0C8', '#FFC2C7', '#A3DAF3', '#C5F2D0', '#FFDDC1', '#FFB7A2', '#A3F7BF', '#FFB3C1', '#C5DFFF', '#FFCCF9', '#D4A5FF']
    plt.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140, colors=colors)
    plt.axis('equal')

    # Save chart to a BytesIO object
    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)
    plt.close()

    return send_file(img, mimetype='image/png')

#route to csv#
@app.route('/export')
def export():
    with sqlite3.connect('database.db') as conn:
        expenses = conn.execute("SELECT * FROM expenses").fetchall()

    # Create CSV response
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Amount', 'Category', 'Description', 'Date'])  # Headers
    writer.writerows(expenses)

    response = Response(output.getvalue(), mimetype='text/csv')
    response.headers["Content-Disposition"] = "attachment; filename=expenses.csv"
    return response

if __name__ == "__main__":
    init_db()
    app.run(debug=True)

