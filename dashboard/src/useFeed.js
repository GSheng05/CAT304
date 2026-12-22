import { useEffect, useState } from "react";
import { api } from "./api";

export function useFeed(legacy) {
  const [notes, setNotes] = useState([]);
  const [online, setOnline] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const [level, setLevel] = useState(null);
  const [status, setStatus] = useState(null);
  const [heard, setHeard] = useState([]);
  const [alertId, setAlertId] = useState(null);

  useEffect(() => {
    let stopped = false, socket, timer, delay = 1000;
    let newest = null, busy = false, pending = false;
    async function load() {
      if (stopped) return;
      if (busy) {
        pending = true;
        return;
      }
      busy = true;
      try {
        const data = await api("notes");
        if (stopped) return;
        // Always replace the snapshot so expired and deleted evidence disappears.
        setNotes(data.notes);
        setStatus(data.status);
        setLoadError(false);
        const max = Math.max(0, ...data.notes.map(note => note.id));
        if (newest !== null && max > newest) {
          setAlertId(max);
          if (document.hidden && "Notification" in window && Notification.permission === "granted") {
            // Some mobile browsers do not implement the Notification constructor.
            try {
              new Notification("ClassGuard", { body: "A new note needs review.", tag: "classguard" });
            } catch { /* The in-app alert remains available. */ }
          }
        }
        newest = Math.max(newest ?? 0, max);
      } catch {
        if (!stopped) {
          setLoadError(true);
          setNotes([]);
          setStatus(null);
        }
      } finally {
        busy = false;
        if (pending) {
          pending = false;
          load();
        }
      }
    }
    function connect() {
      socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
      socket.onopen = () => { delay = 1000; setOnline(true); load(); };
      socket.onclose = () => {
        if (stopped) return;
        setOnline(false);
        setLevel(null);
        load();
        timer = setTimeout(connect, delay);
        delay = Math.min(delay * 2, 15000);
      };
      socket.onmessage = ({ data }) => {
        const message = JSON.parse(data);
        if (message.status) setStatus(message.status);
        if (message.type === "level") setLevel(message);
        if (message.type === "note" || message.type === "refresh") load();
        if (legacy && message.type === "heard") setHeard(old => [message, ...old].slice(0, 8));
      };
    }
    connect();
    load();
    const poll = setInterval(load, 10000);
    window.addEventListener("refresh-notes", load);
    window.addEventListener("focus", load);
    return () => {
      stopped = true;
      clearTimeout(timer);
      clearInterval(poll);
      window.removeEventListener("refresh-notes", load);
      window.removeEventListener("focus", load);
      socket.onclose = null;
      socket.close();
    };
  }, [legacy]);

  return { notes, online, loadError, level, status, heard, alertId, setAlertId };
}
