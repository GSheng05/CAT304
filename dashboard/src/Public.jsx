import { useState } from "react";
import { api } from "./api";
import { useRoute } from "./routes";
import classroom from "../../docs/product/phase1/classroom.webp";

function Application({ token }) {
  const [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const fields = token
    ? [
        ["full_name", "Full name"],
        ["username", "Username"],
      ]
    : [
        ["school_name", "School name"],
        ["address", "School address"],
        ["principal_name", "Principal name"],
        ["principal_email", "Principal email"],
        ["principal_username", "Principal username"],
      ];
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    const body = Object.fromEntries(new FormData(e.currentTarget));
    try {
      await api(
        token ? "invites/accept" : "schools",
        "POST",
        token ? { ...body, token } : body,
      );
      location.replace(token ? "#/joined" : "#/submitted");
    } catch (error) {
      setMessage(
        {
          400: "Invalid invitation.",
          403: "School access restricted.",
          409: "Account already exists or invitation already used.",
          410: "Invitation expired.",
          422: "Check your details and invitation.",
        }[error.status] ||
          "Unable to confirm submission. Check your connection.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <form className="fields" onSubmit={submit}>
      <h1>{token ? "Join your school" : "Register your school"}</h1>
      {fields.map(([name, label]) => (
        <label key={name}>
          {label}
          <input
            required
            name={name}
            type={name.endsWith("email") ? "email" : "text"}
          />
        </label>
      ))}
      <label>
        Password · 12 characters minimum
        <input
          required
          minLength={12}
          maxLength={256}
          type="password"
          name="password"
          autoComplete="new-password"
        />
      </label>
      {message && <p role="alert">{message}</p>}
      <button className="primary" disabled={busy}>
        {token ? "Accept invitation" : "Submit application"}
      </button>
    </form>
  );
}
export default function Public({ brand, children, available }) {
  const route = useRoute();
  const invite = route.startsWith("invite/");
  const sections = {
    how: [
      "How it works",
      "A Jetson checks sounds locally. A private broker carries flagged clips to the verification server. Staff review the evidence and decide what happened.",
    ],
    schools: [
      "For schools",
      "Operators manage installations. Principals organise classrooms and staff. Teachers receive alerts for their assigned rooms.",
    ],
    privacy: [
      "Privacy",
      "Ordinary audio rolls out of memory. Encrypted incident evidence expires under the school’s retention policy. Optional Telegram delivery can share data externally.",
    ],
    faq: [
      "FAQ",
      "To join, submit a school application for operator approval. Teachers use a private invitation link from their principal. Contact your school administrator for access. ClassGuard can miss incidents and raise false alarms.",
    ],
  };
  const current = Object.hasOwn(sections,route) ? sections[route] : null;
  return (
    <div className="public-site">
      <header>
        <a href="#/overview">{brand}</a>
        <nav className="tabs">
          {Object.entries(sections).map(([id, [label]]) => (
            <button
              key={id}
              aria-current={route === id ? "page" : undefined}
              onClick={() => location.assign("#/" + id)}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>
      <main className="welcome">
        <section>
          <small>CLASSGUARD / SCHOOL SAFETY</small>
          <h2>{current?.[0] || "A clearer signal for school safety."}</h2>
          <p>
            {current?.[1] ||
              "Bring classroom alerts, sensor status and staff follow-up into one place. Keep everyday audio on the device."}
          </p>
          <a
            href={route === "register" || invite ? "#/overview" : "#/register"}
          >
            {route === "register" || invite
              ? "Back to sign in"
              : "Register your school"}{" "}
            →
          </a>
          <img src={classroom} alt="Illustrative empty classroom in daylight" />
        </section>
        <section className="panel">
          {available && (route === "register" || invite) ? (
            <Application key={route} token={invite ? route.slice(7) : null} />
          ) : (
            <>
              {route === "submitted" && (
                <p role="status">
                  Application submitted. Awaiting operator approval.
                </p>
              )}
              {route === "joined" && (
                <p role="status">
                  Account created. Your principal assigns classroom access.
                </p>
              )}
              {children}
            </>
          )}
        </section>
      </main>
    </div>
  );
}
