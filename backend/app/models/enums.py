from enum import StrEnum


class GroupRole(StrEnum):
    OWNER = "owner"
    MEMBER = "member"


class MembershipStatus(StrEnum):
    ACTIVE = "active"
    LEFT = "left"
    REMOVED = "removed"


class GroupIcon(StrEnum):
    DEFAULT = "default"
    BEACH = "beach"
    CITY = "city"
    CAMPING = "camping"
    HOME = "home"
    PARTY = "party"
    FOOD = "food"
    TRAVEL = "travel"
    ROAD_TRIP = "road_trip"
    WEDDING = "wedding"
    WORK = "work"
    SPORTS = "sports"
    SHOPPING = "shopping"


class ExpenseCategory(StrEnum):
    OTHER = "other"
    FOOD = "food"
    GROCERIES = "groceries"
    TRANSPORT = "transport"
    ACCOMMODATION = "accommodation"
    ENTERTAINMENT = "entertainment"
    SHOPPING = "shopping"
    HEALTH = "health"
    BILLS = "bills"
    EDUCATION = "education"
    GIFTS = "gifts"
    SPORTS = "sports"
    TRAVEL = "travel"


class TransactionType(StrEnum):
    EXPENSE = "expense"
    INCOME = "income"


class RecurrenceFrequency(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class RecurringStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"
