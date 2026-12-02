#!/usr/bin/env python3
"""Medicine Reminder - Day 57 (2026-12-02)
Practical everyday tool: keep a daily checklist of your medicines,
see what is due next, what you already took, and what you missed.
Unlike a dose calculator, this one tracks the day: add each medicine
once with its dose times, then tick doses off as you take them.

Usage:
    python3 medicine-reminder.py                      # interactive mode
    python3 medicine-reminder.py --test               # self-test
    python3 medicine-reminder.py --add Napa 08:00 14:00 20:00
    python3 medicine-reminder.py --list               # today's schedule
    python3 medicine-reminder.py --take Napa 08:00   # mark a dose taken
    python3 medicine-reminder.py --next               # next dose due
    python3 medicine-reminder.py --missed             # doses missed so far
"""

import argparse
import json
import os
import sys
from datetime import datetime, time, timedelta

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "medicine_reminder_data.json")


def parse_time(text):
    """Parse 'HH:MM' (24-hour) into a datetime.time. Raises ValueError."""
    try:
        hour, minute = text.strip().split(":")
        hour, minute = int(hour), int(minute)
    except (ValueError, AttributeError):
        raise ValueError("somoy HH:MM format e dao, jemon 08:00")
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("ghonta 0-23 ar minute 0-59 er moddhe hote hobe")
    return time(hour, minute)


def load_data(path=DATA_FILE):
    """Load saved medicines + today's taken marks. Returns a dict."""
    if not os.path.exists(path):
        return {"medicines": [], "taken": {}}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    # A new day starts with a clean taken-list.
    if data.get("date") != datetime.now().strftime("%Y-%m-%d"):
        data["taken"] = {}
        data["date"] = datetime.now().strftime("%Y-%m-%d")
    return data


def save_data(data, path=DATA_FILE):
    data["date"] = datetime.now().strftime("%Y-%m-%d")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def add_medicine(data, name, times, note=""):
    """Add one medicine with its dose times (list of 'HH:MM' strings)."""
    parsed = sorted({parse_time(t) for t in times})
    if not parsed:
        raise ValueError("ontoto ekta dose er somoy dao")
    for med in data["medicines"]:
        if med["name"].lower() == name.lower():
            raise ValueError(f"{name} agei add kora ache")
    data["medicines"].append({
        "name": name,
        "times": [t.strftime("%H:%M") for t in parsed],
        "note": note,
    })
    return data


def todays_schedule(data):
    """Today's doses sorted by time: list of (time, medicine name, note)."""
    doses = []
    for med in data["medicines"]:
        for t in med["times"]:
            doses.append((parse_time(t), med["name"], med.get("note", "")))
    return sorted(doses)


def mark_taken(data, name, dose_time, now=None):
    """Mark one dose taken. Returns True, or raises ValueError."""
    now = now or datetime.now()
    key = f"{name}|{dose_time}"
    if key in data.get("taken", {}):
        raise ValueError(f"{name} {dose_time} er dose agei neya hoyeche")
    if not any(m["name"].lower() == name.lower() and dose_time in m["times"]
               for m in data["medicines"]):
        raise ValueError(f"{name} er {dose_time} te kono dose nei")
    data.setdefault("taken", {})[key] = now.strftime("%H:%M")
    return True


def is_taken(data, name, dose_time):
    return f"{name}|{dose_time}" in data.get("taken", {})


def next_dose(data, now=None):
    """Next dose still due today, or None if all taken / none left."""
    now = now or datetime.now()
    for t, name, note in todays_schedule(data):
        if datetime.combine(now.date(), t) >= now and not is_taken(
                data, name, t.strftime("%H:%M")):
            return t, name, note
    return None


def missed_doses(data, now=None):
    """Doses whose time passed today and were not taken."""
    now = now or datetime.now()
    missed = []
    for t, name, note in todays_schedule(data):
        if datetime.combine(now.date(), t) < now and not is_taken(
                data, name, t.strftime("%H:%M")):
            missed.append((t, name, note))
    return missed


def show_list(data, now=None):
    now = now or datetime.now()
    doses = todays_schedule(data)
    if not doses:
        print("\nKono osudh add kora nei — age --add diye add koro.\n")
        return
    print("\n💊 Ajker osudher list")
    print("   " + "-" * 40)
    for t, name, note in doses:
        status = "✅ neya hoyeche" if is_taken(
            data, name, t.strftime("%H:%M")) else "⏳ baki"
        extra = f" ({note})" if note else ""
        print(f"   {t.strftime('%H:%M')}  {name}{extra}  —  {status}")
    nxt = next_dose(data, now)
    if nxt:
        print(f"\n   👉 Porer dose: {nxt[1]}, {nxt[0].strftime('%H:%M')}")
    missed = missed_doses(data, now)
    if missed:
        print(f"   ⚠️  Miss hoyeche: "
              + ", ".join(f"{n} {t.strftime('%H:%M')}" for t, n, _ in missed))
    print("   ⚠️  Doctor er poramorsho chara dose bondho koro na.\n")


def interactive(data):
    print("💊 Medicine Reminder")
    while True:
        print("\n1. Osudh add koro   2. Ajker list dekho   "
              "3. Dose neya mark koro   4. Ber hoyo")
        choice = input("Ki korbe? (1-4): ").strip()
        if choice == "1":
            name = input("Osudher naam: ").strip()
            times = input("Dose er somoy gulo (HH:MM, space diye, "
                          "jemon 08:00 20:00): ").split()
            note = input("Note (khali rakhle cholbe, jemon khawar por): ").strip()
            try:
                add_medicine(data, name, times, note)
                save_data(data)
                print(f"✅ {name} add holo.")
            except ValueError as exc:
                print(f"❌ {exc}")
        elif choice == "2":
            show_list(data)
        elif choice == "3":
            name = input("Kon osudh? ").strip()
            dose_time = input("Koytar dose? (HH:MM): ").strip()
            try:
                mark_taken(data, name, dose_time)
                save_data(data)
                print(f"✅ {name} {dose_time} mark holo.")
            except ValueError as exc:
                print(f"❌ {exc}")
        elif choice == "4":
            break
        else:
            print("1 theke 4 er moddhe dao.")


def run_tests():
    data = {"medicines": [], "taken": {}}
    add_medicine(data, "Napa", ["20:00", "08:00", "14:00"], "khawar por")
    add_medicine(data, "Vitamin", ["09:00"])
    # times are sorted on add
    assert data["medicines"][0]["times"] == ["08:00", "14:00", "20:00"]
    assert [t.strftime("%H:%M") for t, _, _ in todays_schedule(data)] == [
        "08:00", "09:00", "14:00", "20:00"]
    # next dose at 10:00 -> Vitamin 09:00 is missed, Napa 14:00 is next
    now = datetime.combine(datetime.today(), time(10, 0))
    assert next_dose(data, now) == (time(14, 0), "Napa", "khawar por")
    assert [(t.strftime("%H:%M"), n) for t, n, _ in missed_doses(data, now)] == [
        ("08:00", "Napa"), ("09:00", "Vitamin")]
    # mark Napa 08:00 taken -> no longer missed, next dose unchanged
    mark_taken(data, "Napa", "08:00", now)
    assert is_taken(data, "Napa", "08:00")
    assert [(t.strftime("%H:%M"), n) for t, n, _ in missed_doses(data, now)] == [
        ("09:00", "Vitamin")]
    # marking the same dose twice is an error
    try:
        mark_taken(data, "Napa", "08:00", now)
        raise AssertionError("double mark should fail")
    except ValueError:
        pass
    # duplicate medicine is an error; bad time is an error
    try:
        add_medicine(data, "napa", ["10:00"])
        raise AssertionError("duplicate should fail")
    except ValueError:
        pass
    try:
        parse_time("25:00")
        raise AssertionError("bad time should fail")
    except ValueError:
        pass
    print("✅ Sob test pass: Napa 08:00/14:00/20:00 + Vitamin 09:00; "
          "10:00 te porer dose Napa 14:00, miss Vitamin 09:00")


def main():
    parser = argparse.ArgumentParser(description="Medicine Reminder")
    parser.add_argument("--test", action="store_true", help="run self-tests")
    parser.add_argument("--add", nargs="+", default=None,
                        help="osudh add koro: NAME HH:MM [HH:MM ...]")
    parser.add_argument("--note", default="",
                        help="osudh add korar somoy note (jemon 'khawar por')")
    parser.add_argument("--list", action="store_true", help="ajker list dekho")
    parser.add_argument("--take", nargs=2, default=None, metavar=("NAME", "HH:MM"),
                        help="dose neya mark koro")
    parser.add_argument("--next", action="store_true", help="porer dose dekho")
    parser.add_argument("--missed", action="store_true", help="miss kora dose dekho")
    args = parser.parse_args()

    if args.test:
        run_tests()
        return

    data = load_data()
    if args.add:
        try:
            add_medicine(data, args.add[0], args.add[1:], args.note)
            save_data(data)
            print(f"✅ {args.add[0]} add holo: "
                  f"{', '.join(args.add[1:])}")
        except ValueError as exc:
            print(f"❌ {exc}")
            sys.exit(1)
        return
    if args.take:
        try:
            mark_taken(data, args.take[0], args.take[1])
            save_data(data)
            print(f"✅ {args.take[0]} {args.take[1]} mark holo.")
        except ValueError as exc:
            print(f"❌ {exc}")
            sys.exit(1)
        return
    if args.next:
        nxt = next_dose(data)
        print(f"Porer dose: {nxt[1]}, {nxt[0].strftime('%H:%M')}" if nxt
              else "Aj ar kono dose baki nei ✅")
        return
    if args.missed:
        missed = missed_doses(data)
        if missed:
            print("Miss hoyeche: " + ", ".join(
                f"{n} {t.strftime('%H:%M')}" for t, n, _ in missed))
        else:
            print("Kono dose miss hoy ni ✅")
        return
    if args.list:
        show_list(data)
        return
    interactive(data)


if __name__ == "__main__":
    main()
