import type { ReactNode } from "react";
import { Shell } from "@/components/shell";
import "./globals.css";
export const metadata = {
  title: "ChronoRAG • Local workspace",
  description: "ChronoRAG service status and knowledge workspace",
};
export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
