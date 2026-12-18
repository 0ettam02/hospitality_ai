"use client"
import { useState } from "react"
import { useForm } from "react-hook-form"
import { z } from "zod"
import { zodResolver } from "@hookform/resolvers/zod"
import { ArrowRight, LockKeyhole } from "lucide-react"
import { api, Button, Field } from "@/lib/client"
import type { Identity, Credentials } from "@/lib/api"

const schema = z.object({ email: z.string().email(), password: z.string().min(12) })
export function Brand() {
  return <div className="brand"><svg viewBox="0 0 36 36" width="36" height="36" aria-hidden="true">
    <rect x="1" y="1" width="34" height="34" rx="11" fill="currentColor" /><path d="M10 26V15a8 8 0 0116 0v11M15 26V15a3 3 0 016 0v11M8 26h20" stroke="white" fill="none" strokeWidth="2.1" strokeLinecap="round" />
  </svg>Hospitality <span>AI OS</span></div>
}
export function Login({ onLogin }: { onLogin: (user: Identity) => void }) {
  const [error, setError] = useState("")
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Credentials>({ resolver: zodResolver(schema), defaultValues: { email: "admin@hotel.test" } })
  return <main className="login">
    <section><Brand /><form className="stack" onSubmit={handleSubmit(async data => {
      try { onLogin(await api<Identity>("/auth/login", "", "", "POST", data)) }
      catch (e) { setError((e as Error).message) }
    })}><div><span className="eyebrow">Area riservata</span><h1>Bentornato</h1><p>Accedi alla console della tua struttura.</p></div>
      <Field title="Email"><input type="email" autoComplete="email" {...register("email")} /></Field>
      <Field title="Password"><input type="password" placeholder="La tua password" autoComplete="current-password" {...register("password")} /></Field>
      {(error || errors.password || errors.email) && <p role="alert">{error || "Controlla email e password di almeno 12 caratteri."}</p>}
      <Button disabled={isSubmitting}>Accedi alla console <ArrowRight /></Button>
      <small><LockKeyhole size={14} /> Primo accesso con la password in data/initial-password</small>
    </form><span className="muted">Hospitality AI OS · Console locale</span></section>
    <aside className="vista" aria-hidden="true"><div className="moon" /><div className="hill" /><div className="hill near" />
      <div className="hotel-art">{Array.from({ length: 15 }, (_, i) => <i key={i} />)}</div><div className="pool" />
      <div className="tree" /><div className="tree second" /><div className="tree third" /></aside>
  </main>
}
