from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI()

# ТВОИ ДАННЫЕ (позже мы заменим это на реальный API)
@app.get("/api/schedule")
def get_schedule():
    return {
        "status": "ok",
        "data": [
            {"time": "08:00 - 08:40", "subject": "Математика", "room": "Каб. 212"},
            {"time": "08:50 - 09:30", "subject": "Русский язык", "room": "Каб. 305"},
            {"time": "09:40 - 10:20", "subject": "Физика", "room": "Каб. 216"}
        ]
    }

@app.get("/", response_class=HTMLResponse)
def index():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Дневник</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
        <style>
            :root { --bg: #0f172a; --card: rgba(30, 41, 59, 0.7); --text: #f8fafc; --accent: #3b82f6; }
            * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Inter', sans-serif; }
            body { background: var(--bg); color: var(--text); padding: 20px; min-height: 100vh;
                   background-image: radial-gradient(circle at top right, rgba(59, 130, 246, 0.2), transparent 40%); }
            .app { max-width: 480px; margin: 0 auto; }
            h1 { font-size: 1.8rem; font-weight: 800; }
            .sub { color: #94a3b8; font-size: 0.9rem; margin-bottom: 20px; display: block; }
            .card { background: var(--card); padding: 16px; border-radius: 16px; margin-bottom: 12px;
                    backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.05);
                    border-left: 4px solid var(--accent); }
            .time { font-size: 0.8rem; color: #94a3b8; font-weight: 600; }
            .subj { font-size: 1.1rem; font-weight: 600; display: block; margin: 4px 0; }
            .room { font-size: 0.9rem; color: var(--accent); }
            .loader { text-align: center; color: #94a3b8; padding: 20px; }
        </style>
    </head>
    <body>
        <div class="app">
            <h1>Расписание</h1>
            <span class="sub" id="date">Загрузка...</span>
            <div id="list" class="loader">Загрузка уроков...</div>
        </div>
        <script>
            document.getElementById('date').innerText = new Date().toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' });
            fetch('/api/schedule')
                .then(res => res.json())
                .then(res => {
                    if (res.status === 'ok') {
                        const html = res.data.map(item => `
                            <div class="card">
                                <span class="time">${item.time}</span>
                                <span class="subj">${item.subject}</span>
                                <span class="room">${item.room}</span>
                            </div>
                        `).join('');
                        document.getElementById('list').innerHTML = html;
                    } else {
                        document.getElementById('list').innerHTML = '<div class="card">Ошибка данных</div>';
                    }
                })
                .catch(e => {
                    document.getElementById('list').innerHTML = '<div class="card">Ошибка сети</div>';
                });
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
