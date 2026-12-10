"""Тарифы по умолчанию.

Лимиты совпадают с `organizations.models.PLAN_LIMITS`, чтобы старый код
организаций и новый биллинг говорили об одном и том же. Цены — плановые:
оплата пока демонстрационная (счёт подтверждается кнопкой), реальный
провайдер подключается позже.
"""
DEFAULT_PLANS = [
    {
        "code": "pilot",
        "label": "Пилот",
        "tagline": "Для первых классов и знакомства с платформой",
        "price_monthly": 0,
        "price_yearly": 0,
        "currency": "RUB",
        "teachers": 5,
        "classes": 10,
        "students": 200,
        "order_idx": 10,
        "features": [
            "Курсы, уроки и тренажёр ЕГЭ",
            "Классы и домашки с проверкой",
            "Аналитика класса и тетрадь ошибок",
            "Библиотека материалов",
        ],
    },
    {
        "code": "pro",
        "label": "Pro",
        "tagline": "Для активной команды репетиторов",
        "price_monthly": 2490,
        "price_yearly": 24900,
        "currency": "RUB",
        "teachers": 15,
        "classes": 60,
        "students": 800,
        "order_idx": 20,
        "features": [
            "Всё из «Пилота»",
            "Экспорт и импорт курсов",
            "Расширенные лимиты команды",
            "Приоритетная поддержка",
        ],
    },
    {
        "code": "studio",
        "label": "Studio",
        "tagline": "Для школ и крупных студий",
        "price_monthly": 5990,
        "price_yearly": 59900,
        "currency": "RUB",
        "teachers": 30,
        "classes": 200,
        "students": 3000,
        "order_idx": 30,
        "features": [
            "Всё из «Pro»",
            "Максимальные лимиты",
            "Помощь с переносом классов",
            "Ранний доступ к новинкам",
        ],
    },
]

PLAN_CODES = tuple(spec["code"] for spec in DEFAULT_PLANS)
