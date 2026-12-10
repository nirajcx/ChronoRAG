"use client";
import "./globals.css";
import PageError from "./error";

export default function GlobalError({ retry }: { retry: () => void }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-canvas text-ink">
        <main>
          <PageError retry={retry} />
        </main>
      </body>
    </html>
  );
}
