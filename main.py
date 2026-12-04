from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn
import datetime
import os

try:
    from ruobr_api import Ruobr
except ImportError:
    Ruobr = None

app = FastAPI()

PHONE = os.getenv("SCHOOL_PHONE", "+79130795180")
PASSWORD = os.getenv("SCHOOL_PASSWORD", "Cdm0608.")

client = None

def get_client():
    global client
    if client is None and Ruobr:
        try:
            client = Ruobr(PHONE, PASSWORD)
        except Exception as e:
            print(f"Auth error: {e}")
    return client

@app.get("/manifest.json")
def get_manifest():
    return JSONResponse({
        "name": "Дневник", "short_name": "Дневник",
        "start_url": "/", "display": "standalone",
        "background_color": "#0f172a", "theme_color": "#0f172a",
        "icons": [{"src": "https://cdn-icons-png.flaticon.com/512/3389/3389081.png", "sizes": "512x512", "type": "image/png"}]
    })

@app.get("/api/schedule")
def get_schedule():
    c = get_client()
    if not c:
        return {"status": "error", "message": "Клиент не создан (библиотека не загружена или ошибка авторизации)"}
    try:
        today = datetime.date.today().strftime("%Y-%m-%d")
        lessons = c.get_timetable(today, today)
        formatted = []
        for l in lessons:
            formatted.append({
                "time": f"{l.get('start_time', '08:00')} - {l.get('end_time', '08:40')}",
                "subject": l.get('subject', 'Урок'),
                "room": l.get('room', ''),
                "task": l.get('task', '')  # Домашнее задание, если есть
            })
        return {"status": "ok", "data": formatted}
    except Exception as e:
        return {"status": "error", "message": f"Ошибка расписания: {str(e)}"}

@app.get("/api/grades")
def get_grades():
    c = get_client()
    if not c:
        return {"status": "error", "message": "Клиент не создан"}
    try:
        marks = c.get_control_marks()
        formatted = []
        for m in marks:
            formatted.append({
                "subject": m.get('subject', 'Предмет'),
                "mark": str(m.get('mark', '?')),
                "date": m.get('date', '')
            })
        return {"status": "ok", "data": formatted}
    except Exception as e:
        return {"status": "error", "message": f"Ошибка оценок: {str(e)}"}

@app.get("/api/homework")
def get_homework():
    c = get_client()
    if not c:
        return {"status": "error", "message": "Клиент не создан"}
    try:
        today = datetime.date.today().strftime("%Y-%m-%d")
        lessons = c.get_timetable(today, today)
        hw_list = []
        for l in lessons:
            task = l.get('task', '')
            if task:
                hw_list.append({
                    "subject": l.get('subject', 'Предмет'),
                    "task": task
                })
        return {"status": "ok", "data": hw_list}
    except Exception as e:
        return {"status": "error", "message": f"Ошибка ДЗ: {str(e)}"}

@app.get("/", response_class=HTMLResponse)
def index():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <link rel="manifest" href="/manifest.json">
        <title>Дневник</title>
        <style>
            :root { --bg: #0f172a; --card: #1e293b; --text: #f8fafc; --accent: #3b82f6; --accent-glow: rgba(59,130,246,0.4); }
            * { margin: 0; padding: 0; box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
            body { background: var(--bg); color: var(--text); padding-bottom: 80px; background-image: radial-gradient(circle at top, var(--accent-glow), transparent 60%); }
            
            @keyframes slideUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
            .card { animation: slideUp 0.4s ease forwards; opacity: 0; }

            @keyframes shimmer { 0% { background-position: -200% 0; } 100% { background-position: 200% 0; } }
            .skeleton { background: linear-gradient(90deg, #1e293b 25%, #334155 50%, #1e293b 75%); background-size: 200% 100%; animation: shimmer 1.5s infinite; border-radius: 16px; height: 70px; margin-bottom: 12px; }

            header { padding: 30px 20px 20px; }
            h1 { font-size: 1.8rem; font-weight: 800; }
            .content { display: none; padding: 0 20px; }
            .content.active { display: block; }
            
            .card { background: var(--card); border-radius: 16px; padding: 16px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }
            .subject { font-weight: 600; font-size: 1.05rem; }
            .time { color: var(--accent); font-size: 0.85rem; font-weight: bold; }
            .mark { font-size: 1.5rem; font-weight: 800; }
            .error-text { color: #ef4444; font-size: 0.85rem; word-break: break-all; }
            
            .bottom-nav { position: fixed; bottom: 0; left: 0; right: 0; background: rgba(15, 23, 42, 0.9); backdrop-filter: blur(10px); display: flex; justify-content: space-around; padding: 15px 10px; border-top: 1px solid rgba(255,255,255,0.05); z-index: 100; }
            .nav-item { background: none; border: none; color: #64748b; font-weight: bold; font-size: 0.8rem; display: flex; flex-direction: column; align-items: center; gap: 4px; transition: 0.3s; cursor: pointer; }
            .nav-item.active { color: var(--accent); transform: translateY(-3px); }
        </style>
    </head>
    <body>
        <header>
            <h1>Мой Дневник</h1>
            <span id="date" style="color: #94a3b8; font-size: 0.9rem;"></span>
        </header>

        <main>
            <section id="schedule" class="content active"><div id="s-list"></div></section>
            <section id="grades" class="content"><div id="g-list"></div></section>
            <section id="homework" class="content"><div id="h-list"></div></section>
        </main>

        <nav class="bottom-nav">
            <button class="nav-item active" onclick="switchTab('schedule', this)">📅 Уроки</button>
            <button class="nav-item" onclick="switchTab('grades', this)">💯 Оценки</button>
            <button class="nav-item" onclick="switchTab('homework', this)">📚 ДЗ</button>
        </nav>

        <script>
            document.getElementById('date').innerText = new Date().toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' });
            
            function switchTab(tabId, btn) {
                document.querySelectorAll('.content').forEach(el => el.classList.remove('active'));
                document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
                document.getElementById(tabId).classList.add('active');
                btn.classList.add('active');
            }

            function showError(box, res) {
                box.innerHTML = `<div class="card" style="flex-direction: column; align-items: flex-start;">
                    <div class="subject" style="color:#ef4444">Ошибка</div>
                    <div class="error-text">${res.message || 'Неизвестная ошибка'}</div>
                </div>`;
            }

            function loadSchedule() {
                fetch('/api/schedule').then(r=>r.json()).then(res => {
                    const box = document.getElementById('s-list');
                    if(res.status === 'ok' && res.data.length > 0) {
                        box.innerHTML = res.data.map(item => `
                            <div class="card">
                                <div><div class="time">${item.time}</div><div class="subject">${item.subject}</div></div>
                                <div style="color:#94a3b8">${item.room}</div>
                            </div>
                        `).join('');
                    } else if (res.status === 'ok') {
                        box.innerHTML = `<div class="card">На сегодня уроков нет</div>`;
                    } else {
                        showError(box, res);
                    }
                });
            }

            function loadGrades() {
                fetch('/api/grades').then(r=>r.json()).then(res => {
                    const box = document.getElementById('g-list');
                    if(res.status === 'ok' && res.data.length > 0) {
                        box.innerHTML = res.data.map(item => `
                            <div class="card">
                                <div><div class="subject">${item.subject}</div><div style="color:#94a3b8; font-size:0.8rem">${item.date}</div></div>
                                <div class="mark" style="color: ${item.mark >= 4 ? '#10b981' : '#ef4444'}">${item.mark}</div>
                            </div>
                        `).join('');
                    } else if (res.status === 'ok') {
                        box.innerHTML = `<div class="card">Оценок пока нет</div>`;
                    } else {
                        showError(box, res);
                    }
                });
            }

            function loadHomework() {
                fetch('/api/homework').then(r=>r.json()).then(res => {
                    const box = document.getElementById('h-list');
                    if(res.status === 'ok' && res.data.length > 0) {
                        box.innerHTML = res.data.map(item => `
                            <div class="card" style="flex-direction: column; align-items: flex-start;">
                                <div class="time" style="margin-bottom: 5px;">${item.subject}</div>
                                <div>${item.task}</div>
                            </div>
                        `).join('');
                    } else if (res.status === 'ok') {
                        box.innerHTML = `<div class="card">ДЗ не задано</div>`;
                    } else {
                        showError(box, res);
                    }
                });
            }

            document.getElementById('s-list').innerHTML = '<div class="skeleton"></div>';
            document.getElementById('g-list').innerHTML = '<div class="skeleton"></div>';
            document.getElementById('h-list').innerHTML = '<div class="skeleton"></div>';

            loadSchedule();
            loadGrades();
            loadHomework();
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
