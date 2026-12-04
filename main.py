from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn

app = FastAPI()

# --- 1. МАНИФЕСТ ДЛЯ УСТАНОВКИ НА ТЕЛЕФОН (PWA) ---
@app.get("/manifest.json")
def get_manifest():
    return JSONResponse({
        "name": "Дневник",
        "short_name": "Дневник",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0f172a",
        "theme_color": "#0f172a",
        "icons": [{
            "src": "https://cdn-icons-png.flaticon.com/512/3389/3389081.png",
            "sizes": "512x512",
            "type": "image/png"
        }]
    })

# --- 2. ТЕСТОВЫЕ ДАННЫЕ (ПОТОМ ЗАМЕНИМ НА РЕАЛЬНЫЕ) ---
@app.get("/api/schedule")
def get_schedule():
    return {"status": "ok", "data": [
        {"time": "08:00 - 08:40", "subject": "Математика", "room": "212"},
        {"time": "08:50 - 09:30", "subject": "Русский язык", "room": "305"},
        {"time": "09:40 - 10:20", "subject": "Физика", "room": "216"}
    ]}

@app.get("/api/grades")
def get_grades():
    return {"status": "ok", "data": [
        {"subject": "Математика", "mark": "5", "date": "Вчера"},
        {"subject": "Русский", "mark": "4", "date": "2 дня назад"}
    ]}

@app.get("/api/homework")
def get_homework():
    return {"status": "ok", "data": [
        {"subject": "Математика", "task": "Параграф 12, номера 45, 46"},
        {"subject": "Физика", "task": "Упражнение 5 (письменно)"}
    ]}

# --- 3. САМ ИНТЕРФЕЙС (HTML + CSS + JS) ---
@app.get("/", response_class=HTMLResponse)
def index():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <meta name="theme-color" content="#0f172a">
        <link rel="manifest" href="/manifest.json">
        <title>Дневник</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700;800&display=swap" rel="stylesheet">
        <style>
            :root { 
                --bg: #0f172a; 
                --card: #1e293b; 
                --text: #f8fafc; 
                --text-muted: #94a3b8;
                --accent: #3b82f6; 
                --accent-light: rgba(59, 130, 246, 0.15);
            }
            * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Inter', sans-serif; -webkit-tap-highlight-color: transparent; }
            body { 
                background-color: var(--bg); 
                color: var(--text); 
                padding-bottom: 80px; /* Место для нижнего меню */
                background-image: radial-gradient(circle at top right, rgba(59, 130, 246, 0.15), transparent 40%);
            }
            header { padding: 30px 20px 20px; }
            h1 { font-size: 2rem; font-weight: 800; letter-spacing: -0.5px; }
            .date { color: var(--text-muted); font-size: 0.9rem; margin-top: 4px; display: block; text-transform: capitalize; }
            
            .content { display: none; padding: 0 20px; animation: fadeIn 0.3s ease; }
            .content.active { display: block; }
            
            @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

            /* Карточки уроков */
            .card { background: var(--card); border-radius: 20px; padding: 18px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.03); display: flex; align-items: center; gap: 16px; }
            .time-box { background: var(--accent-light); color: var(--accent); padding: 8px 12px; border-radius: 12px; font-weight: 700; font-size: 0.85rem; white-space: nowrap; }
            .info { display: flex; flex-direction: column; gap: 4px; }
            .subject { font-weight: 700; font-size: 1.05rem; }
            .room { color: var(--text-muted); font-size: 0.85rem; }

            /* Карточки оценок */
            .grade-card { background: var(--card); border-radius: 20px; padding: 18px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; }
            .grade-info { display: flex; flex-direction: column; gap: 4px; }
            .grade-mark { font-size: 1.5rem; font-weight: 800; color: #10b981; }
            .grade-mark.bad { color: #ef4444; }

            /* Карточки ДЗ */
            .hw-card { background: var(--card); border-radius: 20px; padding: 18px; margin-bottom: 12px; }
            .hw-subject { color: var(--accent); font-weight: 700; font-size: 0.9rem; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.5px;}
            .hw-task { font-size: 1rem; line-height: 1.5; }

            /* Нижнее меню */
            .bottom-nav { position: fixed; bottom: 0; left: 0; right: 0; background: rgba(30, 41, 59, 0.85); backdrop-filter: blur(16px); display: flex; justify-content: space-around; padding: 15px 10px; border-top: 1px solid rgba(255,255,255,0.05); z-index: 100; }
            .nav-item { background: none; border: none; color: var(--text-muted); font-size: 0.8rem; font-weight: 600; display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 8px 16px; border-radius: 12px; cursor: pointer; transition: 0.2s; }
            .nav-item.active { color: var(--accent); background: var(--accent-light); }
            .nav-icon { font-size: 1.3rem; }

            .loader { text-align: center; color: var(--text-muted); padding: 40px; font-size: 0.9rem; }
        </style>
    </head>
    <body>
        <header>
            <h1>Привет!</h1>
            <span class="date" id="current-date">Загрузка...</span>
        </header>

        <main>
            <!-- Расписание -->
            <section id="schedule" class="content active">
                <div id="schedule-list" class="loader">Загрузка расписания...</div>
            </section>

            <!-- Оценки -->
            <section id="grades" class="content">
                <div id="grades-list" class="loader">Загрузка оценок...</div>
            </section>

            <!-- ДЗ -->
            <section id="homework" class="content">
                <div id="homework-list" class="loader">Загрузка ДЗ...</div>
            </section>
        </main>

        <!-- Нижнее меню -->
        <nav class="bottom-nav">
            <button class="nav-item active" onclick="switchTab('schedule', this)">
                <span class="nav-icon">📅</span> Уроки
            </button>
            <button class="nav-item" onclick="switchTab('grades', this)">
                <span class="nav-icon">💯</span> Оценки
            </button>
            <button class="nav-item" onclick="switchTab('homework', this)">
                <span class="nav-icon">📚</span> ДЗ
            </button>
        </nav>

        <script>
            // Установка даты
            const options = { weekday: 'long', day: 'numeric', month: 'long' };
            document.getElementById('current-date').innerText = new Date().toLocaleDateString('ru-RU', options);

            // Переключение вкладок
            function switchTab(tabId, btn) {
                document.querySelectorAll('.content').forEach(el => el.classList.remove('active'));
                document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
                document.getElementById(tabId).classList.add('active');
                btn.classList.add('active');
            }

            // Функция для запросов к серверу
            async function loadData(endpoint, elementId, renderCallback) {
                try {
                    const res = await fetch(`/api/${endpoint}`);
                    const data = await res.json();
                    const container = document.getElementById(elementId);
                    if (data.status === 'ok') {
                        container.innerHTML = renderCallback(data.data);
                        container.classList.remove('loader');
                    } else {
                        container.innerHTML = '<div class="card">Ошибка загрузки</div>';
                    }
                } catch (e) {
                    document.getElementById(elementId).innerHTML = '<div class="card">Нет связи с сервером</div>';
                }
            }

            // Запуск загрузки данных
            loadData('schedule', 'schedule-list', data => data.map(item => `
                <div class="card">
                    <div class="time-box">${item.time.split(' - ')[0]}</div>
                    <div class="info">
                        <span class="subject">${item.subject}</span>
                        <span class="room">каб. ${item.room}</span>
                    </div>
                </div>
            `).join(''));

            loadData('grades', 'grades-list', data => data.map(item => `
                <div class="grade-card">
                    <div class="grade-info">
                        <span class="subject">${item.subject}</span>
                        <span class="room">${item.date}</span>
                    </div>
                    <div class="grade-mark ${item.mark < 4 ? 'bad' : ''}">${item.mark}</div>
                </div>
            `).join(''));

            loadData('homework', 'homework-list', data => data.map(item => `
                <div class="hw-card">
                    <div class="hw-subject">${item.subject}</div>
                    <div class="hw-task">${item.task}</div>
                </div>
            `).join(''));
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
