// Only a presentation gate. The server must authorise every request and subscription.
// Keep the existing two-field session distinct from unconfirmed school contracts.
export function accessMessage(actor) {
  if (typeof actor?.username !== "string" || !actor.username.trim()) return "Session unavailable";
  const { role, status, school_status: schoolStatus } = actor;
  if (status === "disabled" || status === "inactive") return "Account inactive";
  if (schoolStatus === "rejected") return "School application rejected";
  if (schoolStatus === "suspended") return "School access suspended";
  if (schoolStatus === "pending") return "School approval pending";
  if (status === "pending") return "Account activation pending";
  if (role === "operator") return "Operator workspace required";
  if (role === "principal") return "Principal workspace required";
  if (role !== "teacher" && role !== "admin") return "Unsupported account";
  if (["status", "school_id", "school_status"].some(field => Object.hasOwn(actor, field))) {
    // No tenant-bound dashboard until the scoped server and roles are integrated.
    return "School workspace required";
  }
  return null;
}
