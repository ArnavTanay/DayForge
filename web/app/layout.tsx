import "./globals.css";
import "./ui.css";
import "./theme.css";
export const metadata = { title: "DayForge" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;800&display=swap" /><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=JetBrains+Mono:ital@0;1&display=swap" /></head>
      <body suppressHydrationWarning>{children}</body>
    </html>
  );
}
