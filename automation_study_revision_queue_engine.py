"""Spaced-repetition revision queue using an SM-2 style algorithm."""
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class Card:
    topic: str
    subject: str
    repetitions: int = 0
    ease: float = 2.5
    interval_days: int = 0
    due: date = None
    lapses: int = 0

    def review(self, quality, today):
        """quality 0-5: below 3 is a lapse and restarts the interval."""
        if not 0 <= quality <= 5:
            raise ValueError("quality must be 0-5")
        if quality < 3:
            self.repetitions = 0
            self.interval_days = 1
            self.lapses += 1
        else:
            if self.repetitions == 0:
                self.interval_days = 1
            elif self.repetitions == 1:
                self.interval_days = 6
            else:
                self.interval_days = round(self.interval_days * self.ease)
            self.repetitions += 1
        # SM-2 ease update, floored at 1.3 so intervals never collapse.
        self.ease = max(1.3, self.ease + (0.1 - (5 - quality)
                                          * (0.08 + (5 - quality) * 0.02)))
        self.due = today + timedelta(days=self.interval_days)
        return self.due


class RevisionQueue:
    def __init__(self, today=None, daily_limit=20):
        self.today = today or date.today()
        self.daily_limit = daily_limit
        self.cards = []

    def add(self, topic, subject, due=None):
        card = Card(topic, subject, due=due or self.today)
        self.cards.append(card)
        return card

    def due_today(self):
        due = [c for c in self.cards if c.due <= self.today]
        # Most overdue and most-lapsed first: weakest memory first.
        return sorted(due, key=lambda c: (c.due, -c.lapses, c.ease))

    def todays_session(self):
        return self.due_today()[: self.daily_limit]

    def forecast(self, days=7):
        counts = {}
        for offset in range(days):
            day = self.today + timedelta(days=offset)
            counts[day.isoformat()] = sum(1 for c in self.cards if c.due == day)
        counts["overdue"] = sum(1 for c in self.cards if c.due < self.today)
        return counts

    def subject_load(self):
        load = {}
        for c in self.due_today():
            load[c.subject] = load.get(c.subject, 0) + 1
        return dict(sorted(load.items(), key=lambda kv: -kv[1]))

    def retention_estimate(self):
        """Share of reviewed cards that never lapsed."""
        reviewed = [c for c in self.cards if c.repetitions or c.lapses]
        if not reviewed:
            return None
        clean = sum(1 for c in reviewed if c.lapses == 0)
        return round(100 * clean / len(reviewed), 1)


def demo():
    today = date(2026, 12, 22)
    queue = RevisionQueue(today=today, daily_limit=4)
    seeds = [("Quadratic equations", "Maths"), ("Trigonometry identities", "Maths"),
             ("Photosynthesis", "Science"), ("French Revolution", "History"),
             ("Tenses", "English"), ("Electric circuits", "Science")]
    cards = [queue.add(t, s, due=today - timedelta(days=i % 3))
             for i, (t, s) in enumerate(seeds)]
    print("Due today (weakest first):")
    for c in queue.todays_session():
        print(f"  {c.subject}: {c.topic} (due {c.due})")
    print("Subject load:", queue.subject_load())
    grades = [5, 4, 2, 5, 3, 4]
    print("\nAfter reviewing with grades", grades)
    for card, grade in zip(cards, grades):
        nxt = card.review(grade, today)
        print(f"  {card.topic}: grade {grade} -> next {nxt} "
              f"(interval {card.interval_days}d, ease {card.ease:.2f})")
    print("7-day forecast:", queue.forecast())
    print("Retention estimate %:", queue.retention_estimate())


if __name__ == "__main__":
    demo()
