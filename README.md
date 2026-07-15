# 🎤 AI Voice SQL Assistant

## 📌 Overview

AI Voice SQL Assistant is a Flask-based web application that converts voice or text commands into SQL queries and executes them on a MySQL database.

It allows users to interact with databases using natural language instead of writing SQL manually.

---

## 🚀 Features

- 🎙️ Voice Input
- ⌨️ Text Input
- 🤖 Natural Language to SQL Conversion
- 🛡️ Safe Read-Only SQL Execution
- 🗄️ MySQL Database Integration
- 📊 Displays Query Results in Table Format

---

## 🛠️ Tech Stack

- Python
- Flask
- MySQL
- HTML
- CSS
- JavaScript

---

## 📂 Project Structure

```
voice-sql-assistant/
│
├── app.py
├── db_config.py
├── nl_to_sql.py
├── query_guard.py
├── requirements.txt
├── schema.sql
├── templates/
├── static/
└── README.md
```

---

## ⚙️ Installation

### Clone Repository

```bash
git clone https://github.com/gatha2005/ai-voice-sql-assistant.git
```

### Go to Project Folder

```bash
cd ai-voice-sql-assistant
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Database

- Install MySQL
- Create the database
- Run `schema.sql`

### Run the Project

```bash
python app.py
```

Open:

```
http://localhost:5000
```

---


## 🔮 Future Improvements

- Export results to CSV
- Query history
- Authentication
- Better UI
- Voice output improvements

---

## 👩‍💻 Author

**Gatha Upare**
