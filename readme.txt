Структура проекта
qr-web/
  app.py
  requirements.txt
  templates/
    index.html
  static/
    styles.css
    script.js

# Windows:
(возможно потребуеться удалить папку .venv)

bach

cd qr-web

python -m venv .venv
python -m .venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py

Открывайте: http://localhost:5000 или http://127.0.0.1:5000 или IPv4 адрес компьютера