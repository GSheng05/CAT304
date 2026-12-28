// Authentication stays in the server's same-origin HttpOnly session cookie.
export async function api(path, method = "GET", body) {
  const response = await fetch("/api/" + path, {
    // A stalled monitor read must release the feed's single-flight lock.
    ...((/^(?:monitor|notes)(?:[?]|$)/.test(path) || path === "me") && AbortSignal.timeout && { signal: AbortSignal.timeout(10000) }),
    method, cache: "no-store",
    ...(body && { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  });
  if (response.status === 401 && !["login", "logout", "me"].includes(path)) {
    window.dispatchEvent(new Event("session-ended"));
  }
  if (!response.ok) {
    const laptop = path === "me" && response.status === 404 &&
      ["localhost", "127.0.0.1"].includes(location.hostname) &&
      response.headers.get("X-ClassGuard-Mode") === "laptop";
    throw Object.assign(new Error("Request failed"), { status: response.status, laptop });
  }
  return response.status === 204 ? null : response.json();
}
