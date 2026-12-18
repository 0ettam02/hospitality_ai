import "./globals.css"
import type { ReactNode } from "react"
export const metadata = { title: "Hospitality AI OS", description: "Console operativa alberghiera" }
export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="it"><body>{children}</body></html>
}
