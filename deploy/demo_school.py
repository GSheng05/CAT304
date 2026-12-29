"""Exercise the merged APIs in deploy.demo's disposable loopback database only."""


def onboard(client, passwords, operator_password):
    def call(method, path, **body):
        response = client.request(method, "/api/" + path, json=body or None)
        # Invite tokens and credentials must never appear in diagnostic messages.
        if not response.is_success:
            raise RuntimeError(f"Demo {method} {path.split('/')[0]} returned {response.status_code}")
        return response.json() if response.content else None

    def login(role):
        password = operator_password if role == "operator" else passwords[role]
        actor = call("POST", "login", username=role, password=password)
        if actor["role"] != role or actor["status"] != "active":
            raise RuntimeError("Demo identity did not activate")

    school = call("POST", "schools", school_name="ClassGuard Demonstration", kind="school",
                  address="Synthetic campus", principal_username="principal", principal_name="Demo Principal",
                  principal_email="principal@example.test", password=passwords["principal"])["school"]
    login("operator")
    call("PUT", f"schools/{school['id']}/status", status="active")
    login("principal")
    building = call("POST", "buildings", name="Demo Block")
    room = call("POST", "rooms", building_id=building["id"], name="Room 1", floor="1")
    invite = call("POST", "invites", email="teacher@example.test", expires_in_hours=1)
    call("POST", "logout")
    call("POST", "invites/accept", token=invite["invite_token"], username="teacher",
         full_name="Demo Teacher", password=passwords["teacher"], building_name="Demo Block",
         room_name="Room 1", floor="1")
    login("teacher")
    if call("GET", "rooms")["rooms"]:
        raise RuntimeError("Teacher received access before assignment")
    login("principal")
    call("PUT", "staff/teacher/rooms", room_ids=[room["id"]])
    login("teacher")
    request = call("POST", "sensor-requests", room_id=room["id"])
    path = f"sensor-requests/{request['id']}"
    login("principal")
    call("PUT", path, status="approved")
    login("operator")
    installed = call("PUT", path, status="installed", device_name="room1")
    if installed["status"] != "installed":
        raise RuntimeError("Demo sensor was not installed")
    call("POST", "logout")
