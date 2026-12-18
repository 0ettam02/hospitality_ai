"use client"
import { Badge, Details, type Item } from "@/lib/client"
import { describeScenario, pct, type Scenario } from "@/lib/format"

type Outcome = { case: Scenario; passed: boolean; before: boolean | null; actual: unknown }

function Verdict({ value }: { value: boolean | null }) {
  if (value === null) return <>—</>
  return <Badge state={value ? "completed" : "failed"} />
}

export function Assessment({ evaluation }: { evaluation: Item }) {
  const outcomes: Outcome[] = JSON.parse(evaluation.report)
  const count = outcomes.filter(row => row.passed).length
  const quote = outcomes.some(row => row.actual && typeof row.actual === "object" && "fee" in row.actual)
  const delta = evaluation.previous == null ? null : evaluation.score - evaluation.previous
  return <details className="assessment">
    <summary>{count}/{outcomes.length} verifiche superate · {pct(evaluation.previous)} → {pct(evaluation.score)}</summary>
    {delta != null && <p>Variazione di {new Intl.NumberFormat("it-IT", {
      maximumFractionDigits: 1, signDisplay: "exceptZero"
    }).format(delta * 100)} punti percentuali</p>}
    <div className="scroll">
      <table>
        <thead><tr><th>Scenario</th><th>Precedente</th><th>Candidata</th></tr></thead>
        <tbody>{outcomes.map((row, i) => <tr key={i}>
          <td>{describeScenario(row.case, quote)}</td>
          <td><Verdict value={row.before} /></td>
          <td><Verdict value={row.passed} /></td>
        </tr>)}</tbody>
      </table>
    </div>
    <Details title="Risultati completi" value={evaluation.report} />
  </details>
}
