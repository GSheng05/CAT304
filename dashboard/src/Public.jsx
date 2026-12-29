import {
  AudioLines,
  ShieldCheck,
  Users,
  Network,
  School,
  BookOpen,
  Bell,
  LockKeyhole,
  ArrowRight,
} from "lucide-react";
import { useEffect, useState } from "react";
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
          400: token
            ? "Check the invitation and username."
            : "Use letters, numbers, dots, hyphens or underscores in your username.",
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
            minLength={name.includes("username") ? 3 : 2}
            maxLength={
              name.includes("username")
                ? 64
                : name === "address"
                  ? 400
                  : name === "school_name" || name.endsWith("email")
                    ? 200
                    : 120
            }
            pattern={
              name.includes("username") ? "[a-zA-Z0-9_.\\-]+" : undefined
            }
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
const sections = {
  how: [
    "How it works",
    "From classroom sound to staff review",
    [
      [
        AudioLines,
        "Screen in the classroom",
        "A Jetson checks audio locally. Ordinary sound rolls out of a short memory buffer.",
      ],
      [
        ShieldCheck,
        "Verify in private",
        "Only flagged clips travel to the private server for a second check using speech and sound analysis.",
      ],
      [
        Users,
        "Put staff in control",
        "Authorised staff review the evidence, respond and record what happened. Alerts can be missed or mistaken.",
      ],
    ],
  ],
  schools: [
    "For schools",
    "One campus, three perspectives",
    [
      [
        Network,
        "Operators",
        "Review school applications, coordinate installations and manage device assignments.",
      ],
      [
        School,
        "Principals",
        "Invite teachers, organise rooms, review sensor requests and follow incident trends.",
      ],
      [
        BookOpen,
        "Teachers",
        "Check assigned classrooms, request sensors and respond to relevant incidents.",
      ],
    ],
  ],
  privacy: [
    "Privacy",
    "Classroom audio stays under local control",
    [
      [
        LockKeyhole,
        "Protected evidence",
        "Flagged clips are encrypted in transit and at rest. Stored evidence expires under the school’s retention policy.",
      ],
      [
        Users,
        "Limited access",
        "Teachers see assigned classrooms. Platform operators manage deployments without access to incident recordings.",
      ],
      [
        Bell,
        "Optional phone alerts",
        "Enabling Telegram can send information outside the school network. Review delivery and clip settings before linking.",
      ],
    ],
  ],
  faq: [
    "FAQ",
    "Frequently asked questions",
    [
      [
        "How does our school join?",
        "Register your school and principal account. An operator reviews the application before school access begins.",
      ],
      [
        "How do I join as a teacher?",
        "Open the private link sent by your principal. After registration, ask them to assign your classrooms.",
      ],
      [
        "Does an alert confirm misconduct?",
        "No. ClassGuard can miss events or flag harmless activity. Staff make the assessment and follow school procedures.",
      ],
      [
        "Who can help with access?",
        "Contact your school administrator for an invitation or room assignment. ClassGuard is a CAT304 project at Universiti Sains Malaysia.",
      ],
    ],
  ],
};
function Learn({ id }) {
  const [label, title, items] = sections[id];
  return (
    <section className="learn">
      <small>{label}</small>
      <h2>{title}</h2>
      <div className={id === "faq" ? "questions" : "steps"}>
        {id === "faq"
          ? items.map(([q, a]) => (
              <details key={q}>
                <summary>{q}</summary>
                <p>{a}</p>
              </details>
            ))
          : items.map(([Icon, name, copy]) => (
              <article key={name}>
                <Icon aria-hidden="true" />
                <h3>{name}</h3>
                <p>{copy}</p>
              </article>
            ))}
      </div>
    </section>
  );
}
export default function Public({ brand, children, available, expired }) {
  const route = useRoute();
  const invite = route.startsWith("invite/");
  const apply = route === "register" || invite;
  const info = Object.hasOwn(sections, route);
  const home = route === "overview";
  const marketing = available && !expired && (home || info);
  const title = marketing
    ? info
      ? sections[route][0]
      : "School safety"
    : apply
      ? invite
        ? "Join your school"
        : "Register your school"
      : "Staff sign in";
  useEffect(() => {
    document.title = title + " · ClassGuard";
    window.scrollTo(0, 0);
  }, [title]);
  return (
    <div className="public-site">
      <header>
        <a href="#/overview">{brand}</a>
        <nav className="tabs" aria-label="Explore">
          {Object.entries(sections).map(([id, [label]]) => (
            <button
              key={id}
              aria-current={info && route === id ? "page" : undefined}
              onClick={() => location.assign("#/" + id)}
            >
              {label}
            </button>
          ))}
        </nav>
        <div className="links">
          <a href="#/login">Sign in</a>
          <a className="cta" href="#/register">
            Register school
          </a>
        </div>
      </header>
      {marketing ? (
        <main>
          {home && (
            <section className="hero">
              <div>
                <small>ClassGuard &nbsp; / &nbsp; School safety</small>
                <h1>A clearer signal for school safety.</h1>
                <p>
                  Bring classroom alerts, sensor status and staff follow-up into
                  one place. Keep everyday audio on the device.
                </p>
                <div className="links">
                  <a className="cta" href="#/register">
                    Register your school <ArrowRight size={17} />
                  </a>
                  <a href="#/how">How it works</a>
                </div>
              </div>
              <div className="photo">
                <img src={classroom} alt="Sunlit classroom" />
                <div>
                  <ShieldCheck />
                  <span>
                    <strong>Local screening</strong>
                    <br />
                    Only flagged clips go to the private server.
                  </span>
                </div>
              </div>
            </section>
          )}
          {(home ? Object.keys(sections) : [route]).map((id) => (
            <Learn key={id} id={id} />
          ))}
          <div className="links">
            <a className="cta" href="#/register">
              Register your school <ArrowRight size={16} />
            </a>
            <a href="#/login">Staff sign in</a>
          </div>
        </main>
      ) : (
        <main className="access-page">
          <section>
            <small>ClassGuard / School access</small>
            <h2>
              {invite
                ? "Welcome to your school."
                : apply
                  ? "Set up your school."
                  : "Your school workspace."}
            </h2>
            <p>
              {invite
                ? "Use this invitation once. Your principal will assign your classrooms."
                : apply
                  ? "Create a principal account for operator review. Teachers join by invitation."
                  : "Sign in with the account provided by your school or platform operator."}
            </p>
            <img src={classroom} alt="" />
          </section>
          <section className="panel">
            {available && apply ? (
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
      )}
      <footer>ClassGuard · School safety & incident management</footer>
    </div>
  );
}
