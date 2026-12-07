"""Курс SQL: таблицы, выборки, JOIN и агрегаты."""
from dsl import *

L1 = lesson("Таблицы и SELECT", "🗄️", "Как устроены реляционные базы и как достать данные.", [
    H("ШАГ 1", "Первая выборка", "🗄️"),
    T("Данные в SQL хранятся в <b>таблицах</b>: строки — записи, столбцы — поля. "
      "Команда <code>SELECT</code> выбирает столбцы, <code>FROM</code> указывает таблицу."),
    C("Выбрать все фильмы", "SELECT title, year\nFROM movies;\n\nSELECT *\nFROM movies\nLIMIT 10;"),
    T("<code>*</code> означает «все столбцы». <code>LIMIT</code> ограничивает число строк. "
      "Регистр команд не важен, но принято писать ключевые слова заглавными."),
    T(table(["id", "title", "year"], [
        ["1", "Матрица", "1999"],
        ["2", "Начало", "2010"],
        ["3", "Интерстеллар", "2014"],
    ])),
    choice("Что вернёт <code>SELECT title FROM movies</code>?", [
        "Все столбцы", "Только столбец title", "Все строки и столбцы", "Ошибку"], 1,
        "Верно: перечисленные столбцы и есть выборка.", "SELECT перечисляет нужные столбцы."),
    fill("Выбери все столбцы:", "SELECT ___ FROM movies;", "*", "Звёздочка означает все столбцы."),
    inp("Какое ключевое слово ограничивает количество строк?", "limit", "Последняя строка примера."),
    practice("Представь таблицу как список словарей. Напиши функцию <code>select_titles(rows)</code>, "
             "которая возвращает список значений поля <code>title</code>.",
             "def select_titles(rows):\n    # TODO: собери title из каждой строки\n    return []\n",
             "Используй списковое включение: [row['title'] for row in rows].",
             tests=[test("две строки", "assert select_titles([{'title': 'A'}, {'title': 'B'}]) == ['A', 'B']"),
                    test("пустая таблица", "assert select_titles([]) == []")],
             xp=60, gold=15,
             solution="def select_titles(rows):\n    return [row['title'] for row in rows]"),
])

L2 = lesson("WHERE и сортировка", "🔎", "Фильтры, ORDER BY и LIMIT.", [
    H("ШАГ 2", "Фильтрация", "🔎"),
    T("<code>WHERE</code> оставляет только строки, удовлетворяющие условию. "
      "Операторы: <code>=</code>, <code>!=</code>, <code>&gt;</code>, <code>&lt;</code>, "
      "<code>BETWEEN</code>, <code>IN</code>, <code>LIKE</code>."),
    C("Фильтр и сортировка", "SELECT title, year\nFROM movies\nWHERE year >= 2010\nORDER BY year DESC\nLIMIT 5;"),
    T("<code>ORDER BY year DESC</code> сортирует по убыванию, <code>ASC</code> — по возрастанию. "
      "<code>LIKE 'Ма%'</code> ищет строки, начинающиеся с «Ма»."),
    choice("Что делает <code>ORDER BY year DESC</code>?", [
        "Сортирует по возрастанию", "Сортирует по убыванию",
        "Удаляет столбец year", "Группирует по году"], 1,
        "Верно: DESC — descending, по убыванию.", "DESC означает «вниз»."),
    multi("Отметь корректные условия WHERE:", [
        "year > 2000", "title = 'Матрица'", "year >> 2000", "year BETWEEN 1990 AND 2000"], [0, 1, 3],
        "Верно: >> — не оператор SQL."),
    inp("Какое слово сортирует по возрастанию?", "asc", "Противоположность DESC."),
    practice("Напиши функцию <code>filter_and_sort(rows, min_year)</code>: оставь строки с "
             "<code>year &gt;= min_year</code> и отсортируй по году по убыванию.",
             "def filter_and_sort(rows, min_year):\n    # TODO\n    return rows\n",
             "Сначала отфильтруй, затем sorted(..., key=lambda r: r['year'], reverse=True).",
             tests=[test("фильтр и порядок", "r = filter_and_sort([{'year': 1999}, {'year': 2014}, {'year': 2010}], 2010); assert [x['year'] for x in r] == [2014, 2010], r"),
                    test("пустой результат", "assert filter_and_sort([{'year': 1999}], 2020) == []")],
             difficulty="MEDIUM", xp=70, gold=18,
             solution="def filter_and_sort(rows, min_year):\n    return sorted([r for r in rows if r['year'] >= min_year], key=lambda r: r['year'], reverse=True)"),
])

L3 = lesson("JOIN: две таблицы", "🔗", "Как связать фильмы и жанры по общему ключу.", [
    H("ШАГ 3", "Связи", "🔗"),
    T("Таблицы связывают по ключу. <code>JOIN</code> соединяет строки, у которых совпадает значение. "
      "Например, у фильма есть <code>genre_id</code>, а в таблице genres — название жанра."),
    C("INNER JOIN", "SELECT m.title, g.name\nFROM movies m\nJOIN genres g ON g.id = m.genre_id\nWHERE g.name = 'драма';"),
    T("<b>INNER JOIN</b> оставляет только совпавшие пары. <b>LEFT JOIN</b> сохраняет все строки левой таблицы, "
      "даже если пары справа нет."),
    T(table(["movies.title", "genres.name"], [
        ["Матрица", "фантастика"],
        ["Начало", "фантастика"],
        ["Интерстеллар", "драма"],
    ])),
    choice("Что произойдёт, если у фильма нет genre_id при INNER JOIN?", [
        "Фильм останется с пустым жанром", "Фильм не попадёт в результат",
        "Появится ошибка", "Жанр станет NULL"], 1,
        "Верно: INNER JOIN требует совпадения.", "INNER JOIN оставляет только совпавшие строки."),
    match("Соедини часть запроса и смысл:", ["FROM movies", "JOIN genres", "ON g.id = m.genre_id", "WHERE g.name = 'драма'"],
          ["источник строк", "вторая таблица", "условие связи", "фильтр по жанру"], [0, 1, 2, 3]),
    inp("Какой JOIN сохраняет все строки левой таблицы?", "left join", "LEFT ..."),
    practice("Соедини два списка словарей по ключу. Напиши <code>join_movies(movies, genres)</code>, "
             "которая возвращает список словарей <code>{'title': ..., 'genre': ...}</code> для фильмов, "
             "у которых найден жанр.",
             "def join_movies(movies, genres):\n    # TODO\n    return []\n",
             "Собери словарь genre_id -> name, затем пройди по movies.",
             tests=[test("два совпадения", "m=[{'title':'A','genre_id':1},{'title':'B','genre_id':2}]; g=[{'id':1,'name':'драма'},{'id':2,'name':'комедия'}]; r=join_movies(m,g); assert r == [{'title':'A','genre':'драма'},{'title':'B','genre':'комедия'}], r"),
                    test("без жанра пропускается", "m=[{'title':'A','genre_id':9}]; g=[]; assert join_movies(m,g) == []")],
             difficulty="MEDIUM", xp=80, gold=20,
             solution="def join_movies(movies, genres):\n    by_id = {g['id']: g['name'] for g in genres}\n    return [{'title': m['title'], 'genre': by_id[m['genre_id']]} for m in movies if m.get('genre_id') in by_id]"),
])

L4 = lesson("Агрегаты и GROUP BY", "📊", "COUNT, SUM, AVG и группировка.", [
    H("ШАГ 4", "Считаем итоги", "📊"),
    T("Агрегатные функции считают по группе строк: <code>COUNT(*)</code>, <code>SUM</code>, "
      "<code>AVG</code>, <code>MIN</code>, <code>MAX</code>. <code>GROUP BY</code> задаёт группы."),
    C("Фильмы по годам", "SELECT year, COUNT(*) AS movies\nFROM movies\nGROUP BY year\nHAVING COUNT(*) > 1\nORDER BY movies DESC;"),
    T("<code>WHERE</code> фильтрует строки до группировки, <code>HAVING</code> — уже готовые группы. "
      "Это частая тема на собеседованиях."),
    choice("Чем HAVING отличается от WHERE?", [
        "Ничем", "HAVING фильтрует группы после GROUP BY", "WHERE работает только с числами",
        "HAVING сортирует результат"], 1,
        "Верно: HAVING применяется к агрегатам.", "Порядок выполнения: WHERE → GROUP BY → HAVING."),
    inp("Какая функция считает количество строк?", "count", "COUNT(*)."),
    fill("Посчитай количество фильмов:", "SELECT ___(*) FROM movies;", "count", "Функция-счётчик."),
    practice("Сгруппируй список словарей по полю <code>genre</code> и верни словарь "
             "<code>{жанр: количество}</code>.",
             "def count_by_genre(rows):\n    # TODO\n    return {}\n",
             "Заведи словарь и увеличивай счётчик для каждого жанра.",
             tests=[test("два жанра", "r = count_by_genre([{'genre':'драма'},{'genre':'драма'},{'genre':'комедия'}]); assert r == {'драма':2,'комедия':1}, r"),
                    test("пустой список", "assert count_by_genre([]) == {}")],
             xp=75, gold=18,
             solution="def count_by_genre(rows):\n    out = {}\n    for r in rows:\n        out[r['genre']] = out.get(r['genre'], 0) + 1\n    return out"),
])

COURSE = course("SQL и базы данных", "🗄️",
                "SELECT, WHERE, JOIN и агрегаты — язык, без которого не живёт ни один backend.",
                "MEDIUM", 2, [L1, L2, L3, L4])
