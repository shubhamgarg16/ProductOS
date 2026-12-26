"use client";
import { Head, Loading } from "@/components/ui";
import { useApp } from "@/lib/state";

export default function Settings() {
  const { status: s } = useApp();
  if (!s) return <Loading />;
  return <><Head title="Settings" sub="Settings live in the .env file on the server. Keys are never entered, shown or stored here." />
    <section className="card"><h2>Current setup</h2><div className="scroll"><table><tbody>
      <tr><th scope="row">Mode</th><td>{s.mode === "demo" ? "Demo. Fixed rules write the answers and no AI model is called" : s.on_plan ? `Claude, through ${s.model}. No key and no extra bill` : `Claude, using ${s.model}`}</td></tr>
      {s.on_plan ? <tr><th scope="row">Claude Code</th><td>{s.claude_code_found ? "Installed. Usage counts towards your Claude plan limits" : "Not found. Install it, then run claude once to sign in"}</td></tr> : <>
        <tr><th scope="row">Anthropic key</th><td>{s.anthropic_key_set ? "Set in .env" : s.mode === "live" ? "Not set. Using the Anthropic sign-in on this computer, if there is one" : "Not set"}</td></tr>
        <tr><th scope="row">Estimated spend today</th><td>${s.spent_today_usd.toFixed(3)} of a ${s.daily_limit_usd.toFixed(2)} limit</td></tr></>}
      <tr><th scope="row">GitHub token</th><td>{s.github_token_set ? "Set in .env" : "Not set. Issues can be drafted but not sent"}</td></tr>
      <tr><th scope="row">Largest upload</th><td>{s.max_upload_mb} MB</td></tr></tbody></table></div></section>
    <section className="card"><h2>Turn on Claude</h2><ul className="plain"><li>With your Claude plan: install Claude Code, run claude once to sign in, and set LLM_MODE=plan in the .env file.</li><li>With an API key: set ANTHROPIC_API_KEY in the .env file. This is billed separately.</li><li>Then restart ProductOS.</li></ul>
      <p>In Claude mode, computed facts and up to 400 feedback messages per run go to Anthropic. Emails and phone numbers are removed first and customer ids are replaced, but names inside messages are not. Raw events and payments stay on this computer.</p></section></>;
}
