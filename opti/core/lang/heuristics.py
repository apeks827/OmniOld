"""Confidence heuristics by language for task extraction and materialization."""

# ACTION VERBS BY LANGUAGE
# These are used to detect actionable intent in task titles
ACTION_VERBS = {
    "ru": [
        # Basic action verbs (infinitive forms)
        "отправить", "позвонить", "купить", "написать", "оплатить",
        "забронировать", "записаться", "проверить", "сдать", "подготовить",
        "сделать", "выполнить", "завершить", "обновить", "исправить",
        "создать", "удалить", "добавить", "изменить", "отредактировать",
        "прочитать", "изучить", "просмотреть", "отправить", "получить",
        "связаться", "встретиться", "обсудить", "согласовать", "утвердить",
        "закрыть", "открыть", "заполнить", "загрузить", "скачать",
        "установить", "настроить", "запустить", "остановить", "перезапустить",
        "запланировать", "назначить", "отменить", "подтвердить", "отложить",
        "приготовить", "собрать", "упаковать", "отправить", "доставить",
        "посетить", "поехать", "приехать", "встретить", "проводить",
        "обслужить", "ремонтировать", "починить", "заменить", "купить",
        "продать", "обратиться", "заявить", "пожаловаться", "обратиться",
        "заполнить", "оформить", "подать", "заявку", "документ", "письмо",
        "напомнить", "сообщить", "уведомить", "информировать", "рассказать",
        "объяснить", "показать", "продемонстрировать", "объявить", "объяснить",
        "обдумать", "принять", "решить", "выбрать", "определить", "установить",
        "проверить", "контролировать", "наблюдать", "мониторить", "следить",
        "анализировать", "оценить", "измерить", "сравнить", "проверить",
        "собрать", "систематизировать", "организовать", "упорядочить", "классифицировать"
    ],
    
    "en": [
        # Basic action verbs
        "submit", "call", "buy", "write", "pay", "book", "schedule",
        "check", "deliver", "prepare", "do", "complete", "finish",
        "update", "fix", "create", "delete", "add", "change", "edit",
        "read", "study", "review", "send", "receive", "contact",
        "meet", "discuss", "approve", "confirm", "cancel", "postpone",
        "open", "close", "fill", "upload", "download", "install",
        "configure", "launch", "stop", "restart", "assign",
        "attend", "visit", "go", "arrive", "meet", "conduct",
        "service", "repair", "fix", "replace", "purchase",
        "sell", "apply", "complain", "report", "notify",
        "fill", "process", "submit", "application", "document", "letter",
        "remind", "inform", "notify", "tell", "explain",
        "show", "demonstrate", "announce", "clarify",
        "consider", "accept", "decide", "choose", "determine", "set",
        "verify", "monitor", "observe", "watch", "track",
        "analyze", "assess", "measure", "compare", "inspect",
        "gather", "organize", "arrange", "classify", "categorize"
    ]
}

# DATE/TIME PHRASES BY LANGUAGE
# These help identify temporal context for deadline hints
DATE_PHRASES = {
    "ru": {
        "today": ["сегодня", "сейчас", "прямо сейчас", "сего дня"],
        "tomorrow": ["завтра", "на завтра", "завтра утром", "завтра вечером"],
        "day_after_tomorrow": ["послезавтра", "через день"],
        "next_week": ["на следующей неделе", "на след неделе", "следующая неделя", "в следующую неделю"],
        "friday": ["в пятницу", "к пятнице", "пятница", "до пятницы"],
        "monday": ["в понедельник", "к понедельнику", "понедельник", "до понедельника"],
        "today_evening": ["сегодня вечером", "вечером", "сегодня ночью", "ночью"],
        "morning": ["утром", "завтра утром", "в утро", "с утра"],
        "afternoon": ["после обеда", "днём", "днем", "в обед", "во второй половине дня"],
        "end_of_day": ["до конца дня", "к концу дня", "в конце дня", "завершить сегодня"],
        "time_specific": [
            "в", "в ", "на", "на ", "к", "к ", "до", "до ",
            "в 10", "в 11", "в 12", "в 13", "в 14", "в 15", "в 16", "в 17", "в 18", "в 19", "в 20",
            "в 9", "в 8", "в 7", "в 6", "в 5", "в 4", "в 3", "в 2", "в 1", "в 0"
        ]
    },
    
    "en": {
        "today": ["today", "right now", "today evening", "tonight"],
        "tomorrow": ["tomorrow", "tomorrow morning", "tomorrow evening", "by tomorrow"],
        "day_after_tomorrow": ["day after tomorrow", "in two days"],
        "next_week": ["next week", "by next week", "for next week"],
        "friday": ["on friday", "by friday", "friday", "for friday"],
        "monday": ["on monday", "by monday", "monday", "for monday"],
        "today_evening": ["tonight", "this evening", "today evening"],
        "morning": ["in the morning", "tomorrow morning", "this morning"],
        "afternoon": ["in the afternoon", "this afternoon", "after lunch"],
        "end_of_day": ["end of day", "by end of day", "EOD", "by close of business"],
        "time_specific": [
            "at", "at ", "by", "by ", "on", "on ", "until", "until ",
            "at 10", "at 11", "at 12", "at 13", "at 14", "at 15", "at 16", "at 17", "at 18", "at 19", "at 20",
            "at 9", "at 8", "at 7", "at 6", "at 5", "at 4", "at 3", "at 2", "at 1", "at 0"
        ]
    }
}

# PRIORITY INDICATORS BY LANGUAGE
# These help identify urgency levels
PRIORITY_INDICATORS = {
    "ru": {
        "high": ["срочно", "асап", "немедленно", "сейчас же", "в течение дня", "до завтра", "в ближайшее время"],
        "medium": ["скоро", "на этой неделе", "в ближайшие дни", "в ближайшее время"],
        "low": ["когда-нибудь", "как-нибудь", "не срочно", "когда будет время", "в свободное время"]
    },
    
    "en": {
        "high": ["urgent", "asap", "immediately", "now", "by end of day", "by tomorrow", "as soon as possible"],
        "medium": ["soon", "this week", "in the coming days", "in the near future"],
        "low": ["whenever", "when possible", "no rush", "when you have time", "at your convenience"]
    }
}

# VAGUE PHRASES BY LANGUAGE
# These indicate low-confidence inputs that should be flagged
VAGUE_PHRASES = {
    "ru": [
        # Indicators of vagueness or uncertainty
        "подумать", "что-нибудь", "как-нибудь", "может быть",
        "наверное", "возможно", "что-то", "как-то", "что-либо",
        "какое-то", "какое-либо", "какой-то", "нечто", "вроде",
        "кажется", "похоже", "наверное", "думаю", "вероятно",
        "в принципе", "в общем", "в целом", "вроде бы",
        "что-то такое", "что-то типа", "что-то вроде",
        "ну как-то", "так сказать", "как бы", "вроде как",
        "наверное", "может", "может быть", "возможно",
        "наверное", "вроде", "кажется", "думаю",
        "вот это", "вот то", "вот эти", "вот те",
        "всякие дела", "дела", "всякое", "разное",
        "что-то еще", "еще что-то", "еще что-либо",
        "ну типа", "типа", "вроде того", "что ли",
        "вроде бы", "кажется", "наверное", "может быть",
        "вот это вот", "вот это самое", "вот это все",
        "вот эти вот", "вот эти самые", "вот эти все"
    ],
    
    "en": [
        # Indicators of vagueness or uncertainty
        "think about", "something", "maybe", "perhaps",
        "possibly", "stuff", "thing", "some", "anything",
        "something or other", "some kind of", "sort of",
        "kind of", "somewhat", "rather", "pretty much",
        "in general", "generally", "basically", "mostly",
        "more or less", "approximately", "roughly",
        "something like", "like", "like something",
        "that thing", "that stuff", "that matter",
        "various things", "different things", "other things",
        "something else", "else something", "otherwise",
        "well", "um", "uh", "you know", "like",
        "and stuff", "and things", "and so on",
        "etc", "etcetera", "and all", "all that",
        "this and that", "that and this", "this or that",
        "one thing or another", "anyway", "anyhow"
    ]
}

# CONFIDENCE SCORING RULES
CONFIDENCE_RULES = {
    "ru": {
        "title_clarity_boost": 0.35,  # Boost for having clear action verb in title
        "deadline_hint_boost": 0.47,  # Major boost for having deadline hint
        "structure_bonus": 0.10,      # Bonus for each complete field
        "vague_penalty": -0.50,       # Penalty for vague phrases
        "length_penalty_threshold": 200,  # Penalty for overly long inputs
        "min_length_threshold": 5,    # Minimum length for meaningful input
        "explicit_priority_bonus": 0.15  # Bonus for explicit priority indicator
    },
    
    "en": {
        "title_clarity_boost": 0.35,
        "deadline_hint_boost": 0.47,
        "structure_bonus": 0.10,
        "vague_penalty": -0.50,
        "length_penalty_threshold": 200,
        "min_length_threshold": 5,
        "explicit_priority_bonus": 0.15
    }
}

def get_heuristics_for_language(lang_code: str) -> dict:
    """Get heuristics for a specific language, falling back to English if needed."""
    if lang_code not in ["ru", "en"]:
        lang_code = "en"  # Default fallback
    
    return {
        "action_verbs": ACTION_VERBS[lang_code],
        "date_phrases": DATE_PHRASES[lang_code],
        "priority_indicators": PRIORITY_INDICATORS[lang_code],
        "vague_phrases": VAGUE_PHRASES[lang_code],
        "confidence_rules": CONFIDENCE_RULES[lang_code]
    }