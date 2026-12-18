from datetime import date
from app.core.common import require, Problem
from app.repositories.db import Repo
from app.schemas.actions import Params


def quote(fee, loyal, hour, free_until, available):
    if not available:
        return {"decision": "escalate", "fee": None}
    return {"decision": "quote", "fee": 0 if loyal and hour <= free_until else fee}


class MockMessagingConnector:
    def __init__(self, repo):
        self.repo = repo

    def available(self):
        return True

    def deliver(self, reservation, body, send):
        require(body, "Inserisci il messaggio", 422)
        msg = self.repo.add("messages", reservation_id=reservation, body=body,
                            state="simulated" if send else "draft")
        return {"message_id": msg["id"], "state": msg["state"]}


class MockPMSConnector:
    def __init__(self, repo: Repo):
        self.repo = repo

    def available(self):
        return True

    def free(self, room, start, end, exclude="", late=False):
        require(start and end and start < end, "Intervallo date non valido", 422)
        conflict = self.repo.db.first(
            "SELECT id FROM reservations WHERE hotel_id=? AND room_id=? AND id!=? AND state!='checked_out' "
            "AND (arrival<? OR (arrival=? AND ?)) AND (departure>? OR (departure=? AND late_hour IS NOT NULL))",
            self.repo.hotel, room["id"], exclude, end, end, int(late), start, start)
        return room["state"] != "blocked" and not conflict

    def facts(self, ref, hour):
        repo = self.repo
        booking = repo.one("reservations", reference=ref)
        require(booking, "Prenotazione non trovata", 404)
        room = repo.get("rooms", booking["room_id"])
        guest = repo.get("guests", booking["guest_id"])
        clean = not repo.one("housekeeping_tasks", room_id=room["id"], scheduled=booking["departure"], state="open")
        free = self.free(room, booking["arrival"], booking["departure"], booking["id"], True)
        return booking, room, dict(reference=ref, room=room["number"], loyal=bool(guest["loyal"]),
                                   housekeeping=clean, available=free and clean and booking["state"] != "checked_out",
                                   room_free=free, hour=hour, rate=repo.one("policies")["fee"])

    def call(self, name: str, args: Params, free_until=0):
        repo = self.repo
        ref = args.reference
        start = args.arrival.isoformat() if args.arrival else None
        end = args.departure.isoformat() if args.departure else None
        target = repo.one("rooms", number=args.room) if args.room else None
        if args.room:
            require(target, "Camera inesistente", 404)
        if name == "update_room_status":
            require(target and args.status, "Indica camera e stato", 422)
            repo.edit("rooms", target["id"], state=args.status)
            return {"room": target["number"], "state": args.status}
        if name == "create_reservation":
            require(target and args.guest_id, "Indica camera e ospite", 422)
            repo.get("guests", args.guest_id)
            require(not repo.one("reservations", reference=ref), "Codice già in uso", 409)
            require(self.free(target, start, end), "Camera non disponibile", 409)
            row = repo.add("reservations", reference=ref, guest_id=args.guest_id, room_id=target["id"],
                           arrival=start, departure=end, state="confirmed")
            return {"reference": ref, "id": row["id"]}
        if name == "check_room_availability" and target and start and end:
            return {"room": target["number"], "available": self.free(target, start, end)}
        booking, room, facts = self.facts(ref, args.hour)
        key = booking["id"]
        if name in ("search_reservation", "get_reservation"):
            return {k: booking[k] for k in ("arrival", "departure", "state", "reference")} | {
                "loyal": facts["loyal"], "room": room["number"]}
        if name == "check_room_availability":
            return {"available": facts["room_free"]}
        if name == "check_housekeeping_schedule":
            return {"housekeeping": facts["housekeeping"]}
        if name in ("calculate_late_checkout_fee", "record_late_checkout"):
            result = quote(facts["rate"], facts["loyal"], args.hour, free_until, facts["available"])
            if name == "record_late_checkout" and facts["available"]:
                repo.edit("reservations", key, late_hour=args.hour)
            return result | {"hour": args.hour, "currency": "EUR"}
        if name in ("update_reservation", "assign_room"):
            require(booking["state"] != "checked_out", "Soggiorno concluso", 409)
            require(target or (name == "update_reservation" and (start or end)), "Indica date o camera", 422)
            target = target or room
            start, end = start or booking["arrival"], end or booking["departure"]
            require(self.free(target, start, end, key, bool(booking["late_hour"])), "Camera non disponibile", 409)
            repo.edit("reservations", key, arrival=start, departure=end, room_id=target["id"])
            return dict(reference=ref, room=target["number"], arrival=start, departure=end)
        if name in ("check_in", "check_out"):
            entering = name == "check_in"
            require(booking["state"] == ("confirmed" if entering else "checked_in"), "Stato non valido", 409)
            if entering:
                require(room["state"] == "ready" and not repo.one("reservations", room_id=room["id"],
                        state="checked_in"), "Camera non pronta", 409)
            else:
                repo.edit("rooms", room["id"], state="cleaning")
            row = repo.edit("reservations", key, state="checked_in" if entering else "checked_out")
            return {"reference": ref, "state": row["state"]}
        require(args.body, "Inserisci il dettaglio", 422)
        if name in ("draft_guest_message", "send_simulated_guest_message"):
            return MockMessagingConnector(repo).deliver(key, args.body, name.startswith("send"))
        if name == "create_guest_request":
            row = repo.add("guest_requests", reservation_id=key, body=args.body, state="open")
        elif name == "create_maintenance_ticket":
            row = repo.add("maintenance_tickets", room_id=room["id"], body=args.body, state="open")
        elif name == "create_housekeeping_task":
            row = repo.add("housekeeping_tasks", room_id=room["id"], body=args.body, state="open",
                           scheduled=start or date.today().isoformat())
        else:
            raise Problem("Strumento non registrato", 403)
        return {"created": name, "id": row["id"]}
