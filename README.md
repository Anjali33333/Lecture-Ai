# Lecture-Ai

A Django-based Question Paper Management System with AI-powered features for generating and managing academic question papers.

## Features

- 📝 Question paper generation and management
- 👤 User authentication and profile management
- 📧 Email reminder system for important deadlines
- 🔔 Popup reminder notifications
- 📄 PDF generation and management
- 🎨 Modern and responsive UI

## Setup Instructions

1. Clone the repository:
```bash
git clone https://github.com/Anjali33333/Lecture-Ai.git
cd Lecture-Ai
```

2. Create a virtual environment:
```bash
python -m venv venv
venv\Scripts\activate  # On Windows
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
   - Create a `.env` file in the project root
   - Add your configuration (see `.env.example` if available)

5. Run migrations:
```bash
python manage.py migrate
```

6. Create a superuser:
```bash
python manage.py createsuperuser
```

7. Run the development server:
```bash
python manage.py runserver
```

## Documentation

- [Email Reminder System](EMAIL_REMINDER_SYSTEM.md)
- [Email Setup Instructions](EMAIL_SETUP_INSTRUCTIONS.md)
- [Reminder Popup Guide](REMINDER_POPUP_GUIDE.md)

## Technologies Used

- Django
- Python
- SQLite
- HTML/CSS/JavaScript

## License

This project is licensed under the MIT License.
