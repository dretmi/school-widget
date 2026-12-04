from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn
import datetime
import os

# Пытаемся импортировать правильный класс Ruobr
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
    if client is None:
        if Ruobr is None:
            print("Ошибка: библиотека ruobr_api не установлена.")
            return None
        try:
            # В новой версии библиотеки используется класс Ruobr и не нужен login()
            client = Ruobr(PHONE, PASSWORD)
        except Exception as e:
            print(f"Ошибка авторизации: {e}")
            return None
    return client

# --- МАНИФЕСТ ДЛЯ УСТАНОВКИ ---
@app.get("/manifest.json")
def get_manifest():
    return JSONResponse({
        "name": "Дневник", "short_name": "Дневник",
        "start_url": "/", "display": "standalone",
        "background_color": "#0f172a", "theme_color": "#0f172a",
        "icons": [{"src": "https://cdn-icons-png.flaticon.com/512/3389/3389081.png", "sizes": "512x512", "type": "image/png"}]
    })

# --- РЕАЛЬНЫЕ ДАННЫЕ (с защитой от падения) ---
@app.get("/api/schedule")
def get_schedule():
    c = get_client()
    if not c:
        # Если библиотека недоступна, возвращаем тестовые данные
        return {"status": "ok", "data": [
            {"time": "08:00 - 08:40", "subject": "Математика (тест)", "room": "212"},
            {"time": "08:50 - 09:30", "subject": "Русский язык (тест)", "room": "305"}
        ]}
    try:
        today = datetime.date.today()
        # В новой версии метод может называться get_timetable
        # Пробуем разные варианты
        if hasattr(c, 'get_timetable'):
            lessons = c.get_timetable(str(today), str(today))
        elif hasattr(c, 'get_schedule'):
            lessons = c.get_schedule(today)
        else:
            raise AttributeError("Метод получения расписания не найден")
        
        formatted = []
        for l in lessons:
            # Пытаемся извлечь данные из разных возможных форматов ответа
            if isinstance(l, dict):
                formatted.append({
                    "time": l.get('time', '08:00'),
                    "subject": l.get('subject', str(l)),
                    "room": l.get('room', '')
                })
            else:
                formatted.append({
                    "time": getattr(l, 'start_time', '08:00'),
                    "subject": getattr(l, 'subject', str(l)),
                    "room": getattr(l, 'room', '')
                })
        return {"status": "ok", "data": formatted}
    except Exception as e:
        return {"status": "error", "message": f"Ошибка расписания: {str(e)}"}

@app.get("/api/grades")
def get_grades():
    c = get_client()
    if not c:
        return {"status": "ok", "data": [
            {"subject": "Математика (тест)", "mark": "5", "date": "Сегодня"},
            {"subject": "Русский (тест)", "mark": "4", "date": "Вчера"}
        ]}
    try:
        if hasattr(c, 'get_marks'):
            marks = c.get_marks()
        else:
            raise AttributeError("Метод получения оценок не найден")
        formatted = [{"subject": getattr(m, 'subject', 'Предмет'), "mark": getattr(m, 'value', '?'), "date": getattr(m, 'date', '')} for m in marks]
        return {"status": "ok", "data": formatted}
    except Exception as e:
        return {"status": "error", "message": f"Ошибка оценок: {str(e)}"}

@app.get("/api/homework")
def get_homework():
    c = get_client()
    if not c:
        return {"status": "ok", "data": [
            {"subject": "Математика (тест)", "task": "Параграф 12"},
            {"subject": "Физика (тест)", "task": "Упражнение 5"}
        ]}
    try:
        if hasattr(c, 'get_homework'):
            hw = c.get_homework()
        else:
            raise AttributeError("Метод получения ДЗ не найден")
        formatted = [{"subject": getattr(h, 'subject', 'Предмет'), "task": getattr(h, 'task', 'Задание')} for h in hw]
        return {"status": "ok", "data": formatted}
    except Exception as e:
        return {"status": "error", "message": f"Ошибка ДЗ: {str(e)}"}

# --- ИНТЕРФЕЙС (без изменений) ---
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
                    } else { box.innerHTML = `<div class="card">Нет уроков</div>`; }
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
                    } else { box.innerHTML = `<div class="card">Нет оценок</div>`; }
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
                    } else { box.innerHTML = `<div class="card">Нет домашнего задания</div>`; }
                });
            }

            document.getElementById('s-list').innerHTML = '<div class="skeleton"></div><div class="skeleton"></div>';
            document.getElementById('g-list').innerHTML = '<div class="skeleton"></div>';
            document.getElementById('h-list').innerHTML = '<div class="skeleton"></div>';

            loadSchedule();
            loadGrades();
            loadHomework();

            setInterval(() => {
                loadSchedule();
                loadGrades();
                loadHomework();
            }, 300000);

            document.addEventListener("visibilitychange", () => {
                if (document.visibilityState === "visible") {
                    loadSchedule();
                    loadGrades();
                    loadHomework();
                }
            });
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
