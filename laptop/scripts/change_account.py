"""Give an account a new username and password while the dashboard runs.

The website cannot do this, because a username is the account's key in the database.
Rooms, Telegram, requests, reviews and responses move to the new name. Old audit log
entries keep the old name, because the log can never be changed.
"""
import getpass, os, re, sys

sys.path.insert(1, os.getcwd())
import psycopg
import keep_data
from classguard.secure import USERNAME, _audit, _derive


def move(db, old, new, password):
    """Everything in one transaction, so a problem changes nothing."""
    salt = os.urandom(16)
    with db.transaction():
        user = db.execute("SELECT email FROM cg_users WHERE username=%s FOR UPDATE", (old,)).fetchone()
        if not user:
            raise ValueError(f"There is no account called {old}")
        if new != old:
            if db.execute("SELECT 1 FROM cg_users WHERE lower(username)=lower(%s) AND username<>%s", (new, old)).fetchone():
                raise ValueError(f"The username {new} is already used")
            db.execute("UPDATE cg_users SET email=NULL WHERE username=%s", (old,))
            db.execute("""INSERT INTO cg_users SELECT (jsonb_populate_record(u,
                jsonb_build_object('username',%s::text,'email',%s::text))).* FROM cg_users u WHERE username=%s""",
                       (new, user[0], old))
            # A Telegram connection cannot be renamed while its messages point to it.
            chat = db.execute("SELECT chat_id,linked_at FROM cg_telegram WHERE username=%s", (old,)).fetchone()
            if chat:
                db.execute("CREATE TEMP TABLE moving ON COMMIT DROP AS SELECT * FROM cg_telegram_queue WHERE username=%s", (old,))
                db.execute("DELETE FROM cg_telegram WHERE username=%s", (old,))
                db.execute("INSERT INTO cg_telegram(username,chat_id,linked_at) VALUES (%s,%s,%s)", (new, *chat))
                db.execute("UPDATE moving SET username=%s", (new,))
                db.execute("INSERT INTO cg_telegram_queue SELECT * FROM moving")
            for table, column in (("cg_teacher_rooms", "username"), ("cg_sensor_requests", "requested_by"),
                                  ("cg_sensor_requests", "decided_by"), ("cg_notes", "review_by"), ("cg_notes", "responder")):
                db.execute(f"UPDATE {table} SET {column}=%s WHERE {column}=%s", (new, old))
        db.execute("UPDATE cg_users SET salt=%s,password_hash=%s WHERE username=%s", (salt, _derive(password, salt), new))
        db.execute("DELETE FROM cg_sessions WHERE username IN (%s,%s)", (old, new))  # sign in again
        if new != old:
            db.execute("DELETE FROM cg_users WHERE username=%s", (old,))
        _audit(db, new, f"account {old} renamed to {new}" if new != old else "password changed on the server")


def main():
    env = keep_data.live()
    if not env:
        raise SystemExit("Start the dashboard first.")
    with psycopg.connect(env["CG_DSN"], autocommit=True) as db:
        db.execute("SET lock_timeout = 5000")
        print("Accounts:")
        for name, role, school in db.execute("""SELECT u.username,u.role,coalesce(s.name,'ClassGuard team') FROM cg_users u
                LEFT JOIN cg_schools s ON s.id=u.school_id ORDER BY u.school_id,u.role,u.username"""):
            print(f"  {name}  ({role}, {school})")
        old = input("\nUsername to change: ").strip()
        if not db.execute("SELECT 1 FROM cg_users WHERE username=%s", (old,)).fetchone():
            raise SystemExit(f"There is no account called {old}. Nothing was changed.")
        new = input(f"New username [{old}]: ").strip() or old
        if not re.fullmatch(USERNAME, new) or len(new) < 3 or new == "system":
            raise SystemExit("Use at least 3 letters, numbers, dots, hyphens or underscores. Nothing was changed.")
        password = getpass.getpass("New password, at least 12 characters (nothing shows while you type): ")
        if not 12 <= len(password) <= 256:
            raise SystemExit("The password needs at least 12 characters. Nothing was changed.")
        if getpass.getpass("Type it again: ") != password:
            raise SystemExit("The passwords are different. Nothing was changed.")
        try:
            print("Backup saved first:", keep_data.backup(env["CG_DSN"], env["CG_KEY"], again=True).name)
            move(db, old, new, password)
        except ValueError as exc:
            raise SystemExit(f"{exc}. Nothing was changed.")
        except Exception as exc:  # the full error could show the database password
            raise SystemExit(f"This did not work ({type(exc).__name__}). Nothing was changed.")
    print(f"Done. Sign in as {new} with the new password.")


if __name__ == "__main__":
    main()
