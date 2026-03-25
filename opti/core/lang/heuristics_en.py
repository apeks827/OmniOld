"""English heuristic strategies."""

# Strategy identifiers
STRATEGY_PRIORITY_FIRST = "priority_first"
STRATEGY_QUICK_WINS = "quick_wins"
STRATEGY_DEEP_WORK = "deep_work"

# Heuristic rules and logic descriptions
HEURISTIC_STRATEGIES = {
    STRATEGY_PRIORITY_FIRST: {
        "description": "Focus on high-priority tasks first, regardless of duration.",
        "rules": [
            "Select tasks with priority 'high' or 'urgent'.",
            "Sort by deadline proximity.",
            "Limit to 3 active tasks."
        ]
    },
    STRATEGY_QUICK_WINS: {
        "description": "Complete short tasks (under 15 mins) to build momentum.",
        "rules": [
            "Select tasks with estimated time <= 15 minutes.",
            "Prioritize those with dependencies.",
            "Limit to 5 active tasks."
        ]
    },
    STRATEGY_DEEP_WORK: {
        "description": "Allocate long blocks for complex, high-impact tasks.",
        "rules": [
            "Select tasks requiring > 90 minutes of focused attention.",
            "Schedule during peak energy periods.",
            "Limit to 1 active task at a time."
        ]
    }
}

# Recommendation templates
HEURISTIC_RECOMMENDATIONS = {
    "suggestion": "I suggest starting with '{task_name}' because it's a {priority} task and matches your {strategy} strategy.",
    "warning": "Warning: '{task_name}' is approaching its deadline ({deadline}) but is not yet active."
}