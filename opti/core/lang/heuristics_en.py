"""English heuristics for task extraction."""

# Action verbs
ACTION_VERBS = [
    "submit", "call", "buy", "write", "pay", "book", "schedule",
    "check", "deliver", "prepare", "do", "complete", "finish",
    "update", "fix", "create", "delete", "add", "change", "edit",
    "read", "study", "review", "send", "receive", "contact",
    "meet", "discuss", "approve", "confirm"
]

# Temporal phrases mapped to deadline hints
TEMPORAL_PHRASES = {
    "tomorrow": ["tomorrow"],
    "today": ["today"],
    "day_after_tomorrow": ["day after tomorrow"],
    "friday": ["on friday", "by friday"],
    "monday": ["on monday", "by monday"],
    "next_week": ["next week"],
    "today_evening": ["tonight", "this evening"],
    "morning": ["in the morning", "tomorrow morning"],
    "afternoon": ["in the afternoon", "this afternoon"],
    "end_of_day": ["end of day", "eod", "by end of day"]
}

# Vague phrases that lower confidence
VAGUE_PHRASES = [
    "think about", "something", "maybe", "perhaps",
    "possibly", "stuff", "thing", "kind of", "sort of"
]
