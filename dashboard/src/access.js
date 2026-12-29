// Only a presentation gate. The server must authorise every request and subscription.
// Scoped accounts use the same server-issued identity on login and reload.
export function accessMessage(actor) {
  if (typeof actor?.username !== "string" || !actor.username.trim()) return "Session unavailable";
  const { role, status, school_status: schoolStatus } = actor;
  if (status === "disabled" || status === "inactive") return "Account inactive";
  if (schoolStatus === "rejected") return "School application rejected";
  if (schoolStatus === "suspended") return "School access suspended";
  if (schoolStatus === "pending") return "School approval pending";
  if (status === "pending") return "Account activation pending";
  if (role === "operator") return status === "active" && actor.school_id === null && schoolStatus === null ? null : "Operator workspace required";
  if (role !== "teacher" && role !== "principal") return "Unsupported account";
  if (status !== "active") return "Session unavailable";
  if (actor.school_id === null && schoolStatus === null) return null; // standalone demo
  if (!Number.isSafeInteger(actor.school_id) || actor.school_id <= 0 || schoolStatus !== "active") {
    return "School workspace required";
  }
  return null;
}
