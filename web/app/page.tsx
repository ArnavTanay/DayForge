"use client";
import { useEffect } from "react";
import { markup } from "./markup";

const html = { __html: markup };

export default function Page() {
  useEffect(() => {
    if (document.getElementById("df-app")) return;
    const s = document.createElement("script");
    s.id = "df-app";
    s.src = "/app.js";
    document.body.appendChild(s);
  }, []);
  return <div dangerouslySetInnerHTML={html} />;
}
