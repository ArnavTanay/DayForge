"use client";
import { useEffect } from "react";
import { markup } from "./markup";

const html = { __html: markup };

export default function Page() {
  useEffect(() => {
    if (document.getElementById("df-app")) return;
    (window as any).DAYFORGE_API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8003";
    const load = (src: string, id: string, next?: () => void) => {
      const s = document.createElement("script");
      s.id = id;
      s.src = src;
      if (next) s.onload = next;
      document.body.appendChild(s);
    };
    // connect.js builds on app.js, so it loads second
    load("/app.js", "df-app", () => load("/connect.js", "df-connect", () => load("/ui.js", "df-ui")));
  }, []);
  return <div dangerouslySetInnerHTML={html} />;
}
