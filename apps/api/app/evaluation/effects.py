"""Check observable hotel outcomes while the tool transaction can still roll back."""
from collections import Counter

from app.core.common import require

REQUIRED = {
    "guest_request": ("create_guest_request", "create_housekeeping_task"),
    "maintenance": ("create_guest_request", "create_maintenance_ticket"),
    "change_booking": ("update_reservation",),
}
CREATIONS = {
    "create_guest_request": ("guest_requests", "reservation_id"),
    "create_housekeeping_task": ("housekeeping_tasks", "room_id"),
    "create_maintenance_ticket": ("maintenance_tickets", "room_id"),
}


def validate_effects(repo, spec, params, actions):
    counts = Counter(action["tool"] for action in actions)
    for tool in REQUIRED.get(spec.intent, ()):
        require(counts[tool] == 1, f"Effetto obbligatorio mancante o duplicato · {tool}", 409)

    booking = repo.one("reservations", reference=params.reference)
    for action in actions:
        tool = action["tool"]
        if tool in CREATIONS:
            table, field = CREATIONS[tool]
            target = booking["id"] if field == "reservation_id" else booking["room_id"]
            created = repo.one(table, id=action.get("id"))
            require(created and created[field] == target and created["state"] == "open",
                    "Attività PMS non confermata", 409)
        elif tool in ("draft_guest_message", "send_simulated_guest_message"):
            message = repo.one("messages", id=action.get("message_id"))
            expected = "draft" if tool == "draft_guest_message" else "simulated"
            require(message and message["state"] == expected and message["reservation_id"] == booking["id"],
                    "Comunicazione simulata non confermata", 409)
        elif tool in ("update_reservation", "create_reservation", "assign_room"):
            require(booking, "Prenotazione non confermata", 409)
            room = repo.get("rooms", booking["room_id"])
            require((not params.room or room["number"] == params.room)
                    and (not params.arrival or booking["arrival"] == params.arrival.isoformat())
                    and (not params.departure or booking["departure"] == params.departure.isoformat()),
                    "La prenotazione non corrisponde alla richiesta", 409)
