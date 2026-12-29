import { useSyncExternalStore } from "react";

const listen = (fn) => {
  window.addEventListener("hashchange", fn);
  return () => window.removeEventListener("hashchange", fn);
};
export function useRoute() {
  return useSyncExternalStore(
    listen,
    () => location.hash.slice(2) || "overview",
  );
}
export const labels = {
  overview: "Overview",
  schools: "Schools",
  alerts: "School Alerts",
  deployments: "Deployments",
  devices: "Devices",
  system: "System",
  log: "Audit",
  incidents: "Incidents",
  campus: "Campus",
  people: "People",
  reports: "Reports",
  rooms: "My Classrooms",
  requests: "Requests",
  health: "System Health",
  phone: "Phone Alerts",
  audit: "Audit Log",
  settings: "Settings",
  analytics: "Analytics",
  profile: "Profile",
};
export function sections(user) {
  const primary =
    user.role === "operator"
      ? ["overview", "alerts", "schools", "deployments", "devices", "system", "log"]
      : !user.school_id
        ? ["overview", "incidents", "analytics"]
        : user.role === "principal"
          ? ["overview", "incidents", "campus", "people", "devices", "reports"]
          : ["overview", "rooms", "incidents", "requests"];
  const secondary =
    user.role === "operator"
      ? []
      : [
          "health",
          "phone",
          ...(user.role === "principal"
            ? ["audit", "settings"]
            : user.school_id
              ? ["analytics"]
              : []),
        ];
  return { primary, secondary };
}
