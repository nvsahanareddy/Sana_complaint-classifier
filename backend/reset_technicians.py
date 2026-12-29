"""Rename technicians and set new passwords. Run from the backend folder:  python reset_technicians.py"""
import shutil

from app import auth, db

MIN_LENGTH = 6


def main():
    if not db.DB_PATH.exists():
        print("Database not found. Run this from the backend folder.")
        return
    shutil.copy(db.DB_PATH, f"{db.DB_PATH}.backup")

    with db.connect() as conn:
        workers = conn.execute("SELECT id, name, category, user_id, email FROM workers ORDER BY category, id").fetchall()

    print("Press Enter to leave something unchanged. Press Ctrl+C to stop.\n")
    for w in workers:
        with db.connect() as conn:   # each technician is saved on its own
            user = conn.execute("SELECT id, email, role FROM users WHERE id = ? OR lower(email) = ? ORDER BY id = ? DESC",
                                (w["user_id"], (w["email"] or "").lower(), w["user_id"])).fetchone()
            login = user["email"] if user else "no login yet"
            print(f"{w['name']}  |  {w['category']}  |  {login}")

            name = input("  New name: ").strip() or w["name"]
            email = ""
            if not user:
                email = input("  Email to create a login (Enter to skip): ").strip().lower()
                if email and ("@" not in email or conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone()):
                    print("  That email is invalid or already used. No login created.")
                    email = ""
            elif user["role"] not in ("technician", "technision"):
                print("  This email belongs to a non-technician account, so its password is left alone.")
                user = None

            password = ""
            if user or email:
                password = input("  New password: ").strip()
                if password and len(password) < MIN_LENGTH:
                    print(f"  Too short (at least {MIN_LENGTH} characters). Password not changed.")
                    password = ""

            conn.execute("UPDATE workers SET name = ? WHERE id = ?", (name, w["id"]))
            if user:
                conn.execute("UPDATE users SET name = ? WHERE id = ?", (name, user["id"]))
                if password:
                    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (auth.hash_password(password), user["id"]))
                    print("  Password changed.")
            elif email and password:
                cur = conn.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'technician')",
                                   (name, email, auth.hash_password(password)))
                conn.execute("UPDATE workers SET user_id = ?, email = ? WHERE id = ?", (cur.lastrowid, email, w["id"]))
                print("  Login created.")
            print()
    print("Done. A backup of the old database is in data/app.db.backup")


if __name__ == "__main__":
    main()