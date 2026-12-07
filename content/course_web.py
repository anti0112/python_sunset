"""Курс HTTP и API: запросы, ответы, JSON и клиенты."""
from dsl import *

L1 = lesson("HTTP-запрос", "🌐", "Методы, статус-коды и из чего состоит запрос.", [
    H("ШАГ 1", "Как говорит браузер", "🌐"),
    T("<b>HTTP</b> — протокол запросов и ответов. Клиент отправляет <b>запрос</b> (метод, адрес, заголовки, тело), "
      "сервер возвращает <b>ответ</b> (статус-код, заголовки, тело)."),
    C("Пример запроса", "GET /api/movies?year=2024 HTTP/1.1\nHost: example.com\nAccept: application/json\n\n"),
    T("Основные методы: <code>GET</code> — получить, <code>POST</code> — создать, "
      "<code>PUT/PATCH</code> — обновить, <code>DELETE</code> — удалить. "
      "Статус-коды: <code>200</code> — ок, <code>201</code> — создано, <code>400</code> — ошибка клиента, "
      "<code>401</code> — не авторизован, <code>404</code> — не найдено, <code>500</code> — ошибка сервера."),
    choice("Какой метод создаёт новую запись?", ["GET", "POST", "HEAD", "OPTIONS"], 1,
           "Верно: POST создаёт ресурс.", "GET только читает."),
    multi("Отметь успешные статус-коды:", ["200", "201", "301", "404", "204"], [0, 1, 4],
          "Верно: 2xx — успех, 3xx — редирект, 4xx — ошибка клиента."),
    inp("Какой статус-код означает «не найдено»?", "404", "Самая известная ошибка."),
    match("Соедини метод и действие:", ["GET", "POST", "PATCH", "DELETE"],
          ["прочитать", "создать", "частично обновить", "удалить"], [0, 1, 2, 3]),
    practice("Напиши функцию <code>status_text(code)</code>, которая возвращает текст для кода: "
             "200 → 'ok', 201 → 'created', 400 → 'bad request', 401 → 'unauthorized', "
             "404 → 'not found', 500 → 'server error', иначе 'unknown'.",
             "def status_text(code):\n    # TODO\n    return 'unknown'\n",
             "Удобно использовать словарь.",
             tests=[test("200", "assert status_text(200) == 'ok'"),
                    test("404", "assert status_text(404) == 'not found'"),
                    test("неизвестный", "assert status_text(418) == 'unknown'")],
             xp=60, gold=15,
             solution="def status_text(code):\n    return {200: 'ok', 201: 'created', 400: 'bad request', 401: 'unauthorized', 404: 'not found', 500: 'server error'}.get(code, 'unknown')"),
])

L2 = lesson("JSON и ответы API", "🧾", "Разбираем ответ сервера и достаём данные.", [
    H("ШАГ 2", "JSON", "🧾"),
    T("<b>JSON</b> — текстовый формат обмена данными. Он похож на словари и списки Python: "
      "объекты <code>{}</code>, массивы <code>[]</code>, строки, числа, <code>true/false/null</code>."),
    C("Ответ API", '{\n  "data": [\n    {"id": 1, "name": "Анна", "active": true},\n    {"id": 2, "name": "Борис", "active": false}\n  ],\n  "total": 2\n}'),
    T("В Python JSON разбирают модулем <code>json</code>: <code>json.loads(text)</code> превращает строку в объект, "
      "<code>json.dumps(obj)</code> — обратно в строку. В песочнице Python Quest этот модуль доступен."),
    choice("Чем JSON-объект отличается от массива?", [
        "Ничем", "Объект — это пары ключ-значение, массив — список", "Массив хранит только числа",
        "Объект нельзя вложить в массив"], 1,
        "Верно: {} — объект, [] — массив.", "Смотри на скобки."),
    fill("Разбери JSON-строку в Python-объект:", "data = json.___(text)", "loads", "Загрузить — loads."),
    inp("Что вернёт <code>json.loads('{\"a\": 1}')['a']</code>?", "1", "Это число."),
    practice("Напиши функцию <code>active_names(payload)</code>: получи словарь с ключом "
             "<code>data</code> (список пользователей) и верни имена тех, у кого <code>active</code> истинно.",
             "def active_names(payload):\n    # TODO\n    return []\n",
             "Пройди по payload.get('data', []) и проверь user.get('active').",
             tests=[test("только активные", "p={'data':[{'name':'A','active':True},{'name':'B','active':False}]}; assert active_names(p) == ['A']"),
                    test("пустой ответ", "assert active_names({}) == []")],
             xp=70, gold=18,
             solution="def active_names(payload):\n    return [u['name'] for u in payload.get('data', []) if u.get('active')]"),
])

L3 = lesson("Клиент API", "🔌", "Параметры, заголовки и пагинация.", [
    H("ШАГ 3", "Собираем клиент", "🔌"),
    T("Параметры запроса добавляют после <code>?</code>: <code>/movies?year=2024&amp;genre=драма</code>. "
      "Заголовок <code>Authorization: Bearer TOKEN</code> передаёт токен доступа. "
      "Ответы с большим количеством данных отдают <b>страницами</b>: <code>?page=2&amp;limit=20</code>."),
    C("Псевдокод клиента", "response = requests.get(url, params={'page': 2}, headers={'Authorization': f'Bearer {token}'})\nresponse.raise_for_status()\ndata = response.json()\nfor item in data['results']:\n    print(item['title'])"),
    T("Важно проверять статус ответа и обрабатывать ошибки: сеть может быть недоступна, "
      "а сервер — вернуть <code>429 Too Many Requests</code>. Хороший клиент делает повтор с задержкой."),
    choice("Где в URL находятся query-параметры?", [
        "До домена", "После знака ?", "В заголовке Host", "В теле ответа"], 1,
        "Верно: всё после ? — query-строка.", "Ищи вопросительный знак."),
    multi("Что стоит сделать перед разбором JSON?", [
        "Проверить статус-код", "Доверять любому ответу", "Обработать сетевую ошибку", "Проверить Content-Type"], [0, 2, 3],
        "Верно: проверки делают клиент надёжным."),
    inp("Какой заголовок передаёт токен доступа?", "authorization", "Bearer ..."),
    practice("Напиши <code>build_url(base, path, params)</code>: собери адрес с query-строкой, "
             "отсортированной по ключам, пропуская значения <code>None</code>. "
             "Пример: <code>build_url('https://api.dev', '/movies', {'b': 2, 'a': 1})</code> → "
             "<code>'https://api.dev/movies?a=1&amp;b=2'</code>.",
             "def build_url(base, path, params):\n    # TODO\n    return base + path\n",
             "Собери пары 'key=value', отсортируй и присоедини через '&'.",
             tests=[test("два параметра", "assert build_url('https://api.dev', '/movies', {'b': 2, 'a': 1}) == 'https://api.dev/movies?a=1&b=2'"),
                    test("без параметров", "assert build_url('https://api.dev', '/movies', {}) == 'https://api.dev/movies'"),
                    test("None пропускается", "assert build_url('https://api.dev', '/movies', {'a': 1, 'b': None}) == 'https://api.dev/movies?a=1'")],
             difficulty="MEDIUM", xp=80, gold=20,
             solution="def build_url(base, path, params):\n    items = [f'{k}={v}' for k, v in sorted((params or {}).items()) if v is not None]\n    query = '&'.join(items)\n    return base.rstrip('/') + path + (('?' + query) if query else '')"),
])

COURSE = course("HTTP и API", "🌐",
                "Запросы, статус-коды, JSON и сборка собственного API-клиента.",
                "MEDIUM", 2, [L1, L2, L3])
