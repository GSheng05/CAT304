import { Inbox } from "lucide-react";

export default function Empty({ title, children, icon: Icon = Inbox }) {
  return (
    <div className="empty">
      <Icon aria-hidden="true" />
      <b>{title}</b>
      {children && <span>{children}</span>}
    </div>
  );
}
