NADARAYA FEST — TUGAS INDIVIDU 8

Fitur:
- Login/logout menggunakan session.
- Password di-hash menggunakan Werkzeug.
- Role admin dan customer dengan decorator login_required dan role_required.
- API JWT: POST /api/token dan GET /api/profile.
- Secret dibaca dari environment variable.
- .env diabaikan Git dan .env.example disediakan.
- Website festival, katalog tiket, pemesanan simulasi, dan pengelolaan tiket admin.

MENJALANKAN DI WINDOWS
1. Buka folder project di VS Code.
2. python -m venv venv
3. .\venv\Scripts\activate
4. pip install -r requirements.txt
5. Salin .env.example menjadi .env, lalu ganti SECRET_KEY dan JWT_SECRET_KEY dengan string acak yang panjang dan berbeda.
6. python app.py
7. Buka http://127.0.0.1:5000

AKUN DEMO
Admin: admin / admin123
Customer: customer / customer123
Ganti password sebelum deployment melalui ADMIN_PASSWORD dan CUSTOMER_PASSWORD di .env atau environment platform.

UJI ROLE
Admin: /admin/tiket
Customer: /pesan
Belum login akan diarahkan ke login. Role yang salah akan mendapat HTTP 403.

UJI JWT
POST /api/token dengan JSON {"username":"customer","password":"customer123"}.
Gunakan access_token pada header Authorization: Bearer <token> untuk GET /api/profile.
Tanpa token, /api/profile mengembalikan HTTP 401.

DEPLOY RENDER
Build command: pip install -r requirements.txt
Start command: gunicorn app:app
Atur SECRET_KEY, JWT_SECRET_KEY, ADMIN_PASSWORD, CUSTOMER_PASSWORD pada Environment Render.
Data tiket dan pemesanan masih simulasi di memori dan tidak tersimpan permanen setelah server restart.
