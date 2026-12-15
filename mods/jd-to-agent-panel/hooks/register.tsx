import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, RenderChildren } from 'claude-code'

import type {
  JdAcceptance,
  JdChatMsg,
  JdForm,
  JdRun,
  JdSandbox,
  JdScenario,
  JdView,
} from '../types'

// ---------------------------------------------------------------- state

const P = 'jd-to-agent-panel'
const PANE = 'jd-to-agent'

const EMPTY_FORM: JdForm = { role: '', repo: '', branch: '', jds: [''] }
const EMPTY_SANDBOX: JdSandbox = {
  sessionId: '',
  started: false,
  busy: false,
  messages: [],
  draft: '',
  mcp: [],
  dropped: [],
  skills: 0,
  kb: 0,
}
const EMPTY_ACCEPTANCE: JdAcceptance = { running: false, scenarios: [] }

const form = atom({ plugin: 'jd-to-agent-panel', key: 'form' } as const, EMPTY_FORM, { shape: 'form-1' })
const run = atom({ plugin: 'jd-to-agent-panel', key: 'run' } as const, null as JdRun | null, { shape: 'run-1' })
const view = atom({ plugin: 'jd-to-agent-panel', key: 'view' } as const, { tab: 'build' as const, showRaw: false } as JdView, {
  shape: 'view-1',
})
const sandbox = atom({ plugin: 'jd-to-agent-panel', key: 'sandbox' } as const, EMPTY_SANDBOX, { shape: 'sandbox-1' })
const acceptance = atom({ plugin: 'jd-to-agent-panel', key: 'acceptance' } as const, EMPTY_ACCEPTANCE, {
  shape: 'acceptance-1',
})
const rawTick = atom({ plugin: 'jd-to-agent-panel', key: 'rawTick' } as const, 0)

const PHASES = [
  'Starting',
  'Normalize the job descriptions',
  'Knowledge base',
  'Tool inventory',
  'Map tools to MCP servers',
  'Build missing MCPs',
  'Role skills',
  'Bootstrap and acceptance',
  'Deliver to staging',
]

// ------------------------------------------------- module-only working state
// These start over at a reload, which also ends any child process this module
// started; session.start marks such runs as interrupted.

type Ctl = { stop: () => void; isStopped: boolean }

let claudeBin: string | undefined
let home = ''
let buildCtl: Ctl | undefined
let chatCtl: Ctl | undefined
let setupCtl: Ctl | undefined
const acceptCtls = new Set<Ctl>()
let raw: string[] = []
let lastRawBump = 0
/** The Agent-Builder clone this session runs in, when it runs in one. */
let autoRepo = ''
/** This session is one of the panel's own `claude -p` children. */
let isChild = false

// ---------------------------------------------------------------- helpers

type Opts = {
  stagingRoot: string
  defaultRepo: string
  buildPermissionMode: string
  sandboxPermissionMode: string
  judgeModel: string
  openOnSkill: boolean
}

/** The shared repo, used when no repo is set and the session isn't in a clone of it. */
const SHARED_REPO = 'Just-Sendem/Agent-Builder'

/** The repo a build reads and Approve pushes to when the form leaves it blank. */
function repoDefault(opts: Opts): string {
  return opts.defaultRepo.trim() || autoRepo || SHARED_REPO
}

const FILL_TOOL = 'mcp__jd-to-agent-panel__fill_panel'

const SKILL_REDIRECT = `The jd-to-agent panel is now open beside the chat. Builds run there, not in this conversation: the panel stages the bundle in a local folder, sandboxes it, runs its acceptance scenarios, and pushes only when the user presses Approve.

Do not run the jd-to-agent phases here.

If the user's message holds job descriptions (pasted text), a role name, a repo or a branch, call the ${FILL_TOOL} tool (load it with ToolSearch first if it is not loaded) to put them in the panel: each posting's full text as one item of \`jds\`, unchanged. For a link or a file, read it first and pass its text. Then tell the user, in a sentence or two, to check the panel and press Build.

If they gave none, tell them in one sentence that the panel is open and to paste their job descriptions there.`

function expand(p: string): string {
  const t = p.trim()
  if (t === '~') return home
  if (t.startsWith('~/')) return home + t.slice(1)
  return t
}

function tilde(p: string): string {
  return home && p.startsWith(home) ? '~' + p.slice(home.length) : p
}

function slugOf(role: string): string {
  return role
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60)
}

function stamp(): string {
  const d = new Date()
  const z = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}-${z(d.getHours())}${z(d.getMinutes())}${z(d.getSeconds())}`
}

function uuid(): string {
  const b = new Uint8Array(16)
  crypto.getRandomValues(b)
  b[6] = ((b[6] ?? 0) & 0x0f) | 0x40
  b[8] = ((b[8] ?? 0) & 0x3f) | 0x80
  const h = [...b].map(x => x.toString(16).padStart(2, '0')).join('')
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`
}

function clip(s: string, n: number): string {
  return s.length > n ? s.slice(0, n - 1) + '…' : s
}

function firstLine(s: string): string {
  return (s.split('\n').find(l => l.trim() !== '') ?? '').trim()
}

function lastLine(s: string): string {
  const lines = s.trim().split('\n')
  return (lines[lines.length - 1] ?? '').trim()
}

function elapsed(from: number, to?: number): string {
  const s = Math.max(0, Math.round(((to ?? Date.now()) - from) / 1000))
  const m = Math.floor(s / 60)
  return m > 0 ? `${m}m ${String(s % 60).padStart(2, '0')}s` : `${s}s`
}

function pushRaw($: EngineInterface, src: string, text: string) {
  for (const line of text.split('\n')) {
    if (line === '') continue
    raw.push(`[${src}] ${clip(line, 2000)}`)
  }
  if (raw.length > 600) raw = raw.slice(-600)
  const now = Date.now()
  if (now - lastRawBump > 400) {
    lastRawBump = now
    void update($, rawTick, n => n + 1)
  }
}

/** Reads a stream-json child to its end, a line at a time. */
async function drain(
  $: EngineInterface,
  request: { argv: string[]; cwd?: string; input?: string; env?: Record<string, string> },
  src: string,
  onLine: (line: string, obj: Record<string, unknown> | undefined) => void,
  ctl: Ctl,
): Promise<{ code: number | null; tail: string }> {
  const stream = $.process.spawn(request)
  ctl.stop = () => {
    ctl.isStopped = true
    void stream.return(undefined as never).catch(() => undefined)
  }
  let buf = ''
  const tail: string[] = []
  const handle = (line: string) => {
    if (line.trim() === '') return
    let obj: Record<string, unknown> | undefined
    if (line.startsWith('{')) {
      try {
        obj = JSON.parse(line) as Record<string, unknown>
      } catch {
        obj = undefined
      }
    }
    if (!obj) {
      tail.push(line)
      if (tail.length > 20) tail.shift()
    }
    onLine(line, obj)
  }
  let code: number | null = null
  try {
    while (true) {
      const r = await stream.next()
      if (r.done) {
        code = r.value?.code ?? null
        break
      }
      pushRaw($, src, r.value.text)
      buf += r.value.text
      const parts = buf.split('\n')
      buf = parts.pop() ?? ''
      for (const p of parts) handle(p)
    }
  } catch (err) {
    if (!ctl.isStopped) tail.push(String(err))
  }
  if (buf) handle(buf)
  return { code, tail: tail.join('\n') }
}

type Block = { type?: string; text?: string; name?: string; input?: Record<string, unknown> }

function blocksOf(obj: Record<string, unknown>): Block[] {
  const msg = obj.message as { content?: unknown } | undefined
  return Array.isArray(msg?.content) ? (msg.content as Block[]) : []
}

function str(x: unknown): string {
  return typeof x === 'string' ? x : ''
}

function describeTool(name: string, input: Record<string, unknown> | undefined, dir: string): string {
  const i = input ?? {}
  const path = (p: string) => tilde(dir && p.startsWith(dir + '/') ? p.slice(dir.length + 1) : p)
  switch (name) {
    case 'Write':
    case 'Edit':
    case 'MultiEdit':
    case 'Read':
    case 'NotebookEdit':
      return `${name} ${path(str(i.file_path) || str(i.notebook_path))}`
    case 'Bash':
      return `Bash: ${clip(firstLine(str(i.command)), 140)}`
    case 'WebSearch':
      return `Search: ${clip(str(i.query), 140)}`
    case 'WebFetch':
      return `Fetch: ${clip(str(i.url), 140)}`
    case 'Skill':
      return `Skill: ${str(i.skill) || str(i.name)}`
    case 'Glob':
    case 'Grep':
      return `${name}: ${clip(str(i.pattern), 120)}`
    case 'Task':
    case 'Agent':
      return `Subagent: ${clip(str(i.description), 120)}`
    case 'TodoWrite':
      return 'Updated its checklist'
    default:
      return name
  }
}

function phaseOfPath(p: string): number {
  if (p.endsWith('/report.md') && !p.includes('/bundle/')) return 8
  const at = p.indexOf('/bundle/')
  if (at < 0) return 0
  const rel = p.slice(at + '/bundle/'.length)
  if (rel === 'role-profile.md') return 1
  if (rel.startsWith('kb/')) return 2
  if (rel === 'tools/tool-map.md') return 3
  if (rel === '.mcp.json' || rel === '.mcp.optional.json') return 4
  if (rel.startsWith('mcp/')) return 5
  if (rel.startsWith('skills/')) return 6
  if (['CLAUDE.md', 'setup.sh', 'acceptance.md', 'README.md'].includes(rel)) return 7
  return 0
}

async function resolveClaude($: EngineInterface): Promise<string> {
  if (claudeBin) return claudeBin
  const candidates = [
    'claude',
    `${home}/.local/bin/claude`,
    '/opt/homebrew/bin/claude',
    '/usr/local/bin/claude',
    `${home}/.claude/local/claude`,
  ]
  let found: string | undefined
  for (const c of candidates) {
    try {
      const r = await $.process.run(['/bin/bash', `${$.plugin.root}/scripts/clean-env.sh`, c, '--version'], {
        timeoutMs: 20000,
      })
      if (r.exitCode === 0) {
        found = c
        break
      }
    } catch {
      // try the next one
    }
  }
  if (!found) {
    throw new Error('Could not find the claude CLI (tried PATH, ~/.local/bin, /opt/homebrew/bin, /usr/local/bin).')
  }
  // The build and the sandbox are sessions of their own, signed in with the
  // CLI's own login, not the session this panel lives in.
  const st = await $.process.run(['/bin/bash', `${$.plugin.root}/scripts/clean-env.sh`, found, 'auth', 'status'], {
    timeoutMs: 20000,
  })
  let loggedIn = false
  try {
    loggedIn = (JSON.parse(st.stdout) as { loggedIn?: boolean }).loggedIn === true
  } catch {
    loggedIn = st.exitCode === 0
  }
  if (!loggedIn) {
    throw new Error(
      `The claude CLI at ${found} is not signed in, so it can't run the build or the sandbox. Run \`claude auth login\` in a terminal, then try again.`,
    )
  }
  claudeBin = found
  return found
}

function claudeArgv($: EngineInterface, bin: string, args: string[]): string[] {
  return ['/bin/bash', `${$.plugin.root}/scripts/clean-env.sh`, bin, ...args]
}

async function sh(
  $: EngineInterface,
  script: string,
  args: string[],
  timeoutMs = 600000,
): Promise<{ ok: boolean; out: string }> {
  const r = await $.process.run(['/bin/bash', `${$.plugin.root}/scripts/${script}`, ...args], {
    timeoutMs,
    env: { GIT_TERMINAL_PROMPT: '0' },
  })
  const out = [r.stdout, r.stderr].filter(Boolean).join('\n').trim()
  return { ok: r.exitCode === 0, out }
}

async function setNote($: EngineInterface, note: string | undefined) {
  await update($, view, v => ({ ...v, note, confirm: undefined }))
}

// ---------------------------------------------------------------- build

function buildPrompt(o: {
  role: string
  slug: string
  dir: string
  repoPath: string
  jdCount: number
}): string {
  const skill = `${o.repoPath}/meta-skill/jd-to-agent`
  return `Use the jd-to-agent skill: read ${skill}/SKILL.md in full and follow it, with the templates in ${skill}/templates/ and the finished bundles in ${o.repoPath}/roles/ as examples.

Role: ${o.role}
Role slug: ${o.slug}
Job descriptions: ${o.jdCount} file(s) in ${o.dir}/jds/ (jd-1.md and on). Treat them as postings for this one role.

This run is headless and staged. These rules replace the skill's Phase 8 delivery steps:
- Write the whole bundle into ${o.dir}/bundle/. The files that would go in roles/${o.slug}/ go directly in bundle/ (bundle/CLAUDE.md, bundle/kb/, bundle/skills/ and so on).
- Do not create, change or delete anything in ${o.repoPath} or anywhere else outside ${o.dir}. Read the repo only.
- Do not run git, create branches, commit, push or open pull requests, and do not call propose_skills or suggest_connectors. A person reviews the bundle in a sandbox and pushes it from there.
- Nobody can answer questions during this run. Where the skill says to stop and ask, pick the majority reading and record it in README.md.
- Keep scratch work (virtualenvs, clones, test output) under ${o.dir}/work/, never in bundle/. Before finishing, remove *.egg-info, __pycache__, .venv, .pytest_cache and node_modules from bundle/.
- When you start each phase, print a line on its own: PHASE <n>: <name>, with n from 1 to 8.
- Finish by writing ${o.dir}/report.md with the Phase 8 report (bundle location, counts, tests run and their results, defaults chosen, gaps), then print PHASE 8: Deliver.`
}

async function startBuild($: EngineInterface, opts: Opts) {
  const f = await read($, form)
  const prev = await read($, run)
  if (prev?.status === 'building') return
  const role = f.role.trim()
  const jds = f.jds.map(j => j.trim()).filter(j => j !== '')
  const slug = slugOf(role)
  if (!slug) return setNote($, 'Give the role a name first.')
  if (jds.length === 0) return setNote($, 'Paste at least one job description.')
  const repoSpec = f.repo.trim() || repoDefault(opts)
  const stagingRoot = expand(opts.stagingRoot)
  const dir = prev && prev.slug === slug ? prev.dir : `${stagingRoot}/${slug}-${stamp()}`
  const startedAt = Date.now()

  buildCtl = { stop: () => undefined, isStopped: false }
  const ctl = buildCtl
  raw = []
  await update($, view, v => ({ ...v, tab: 'build' as const, note: undefined, confirm: undefined }))
  await update($, sandbox, () => EMPTY_SANDBOX)
  await update($, acceptance, () => EMPTY_ACCEPTANCE)
  await update($, run, () => ({
    status: 'building' as const,
    dir,
    slug,
    role,
    repo: repoSpec,
    repoPath: '',
    phase: 0,
    activity: [`Staging in ${tilde(dir)}`],
    startedAt,
    sandboxReady: false,
  }))
  const log = (line: string, patch: Partial<JdRun> = {}) =>
    update($, run, r => (r ? { ...r, ...patch, activity: [...r.activity, line].slice(-80) } : r))
  const fail = (error: string) =>
    update($, run, r => (r ? { ...r, status: "failed" as const, error, endedAt: Date.now() } : r))

  try {
    const bin = await resolveClaude($)
    await log(`Resolving target repo ${repoSpec}`)
    const repo = await sh($, 'resolve-repo.sh', [repoSpec, `${stagingRoot}/.repos`])
    if (!repo.ok) return fail(`Could not resolve the target repo: ${repo.out}`)
    const repoPath = lastLine(repo.out)
    const skillPath = `${repoPath}/meta-skill/jd-to-agent/SKILL.md`
    if (!(await $.fs.exists(skillPath))) return fail(`No jd-to-agent skill at ${tilde(skillPath)}`)
    await log(`Using ${tilde(skillPath)}`, { repoPath })

    await $.process.run([
      '/bin/rm',
      '-rf',
      `${dir}/bundle`,
      `${dir}/sandbox`,
      `${dir}/jds`,
      `${dir}/build.log`,
      `${dir}/report.md`,
      `${dir}/acceptance-results.md`,
    ])
    await $.process.run(['/bin/mkdir', '-p', `${dir}/jds`, `${dir}/bundle`, `${dir}/work`])
    for (const [i, jd] of jds.entries()) await $.fs.write(`${dir}/jds/jd-${i + 1}.md`, jd + '\n')
    await $.fs.write(
      `${dir}/prompt.md`,
      buildPrompt({ role, slug, dir, repoPath, jdCount: jds.length }),
    )
    if (ctl.isStopped) return

    await log(`Running jd-to-agent with ${jds.length} job description${jds.length > 1 ? 's' : ''}`)
    let result: { isError: boolean; text: string; cost?: number } | undefined
    const { code, tail } = await drain(
      $,
      {
        argv: [
          '/bin/bash',
          `${$.plugin.root}/scripts/build.sh`,
          dir,
          bin,
          opts.buildPermissionMode,
          `${dir}/prompt.md`,
          repoPath,
        ],
      },
      'build',
      (line, obj) => {
        if (!obj) return void log(`stderr: ${clip(line, 200)}`)
        if (obj.type === 'system' && obj.subtype === 'init') {
          return void log(`Session started (${str(obj.model) || 'default model'})`)
        }
        if (obj.type === 'assistant') {
          for (const b of blocksOf(obj)) {
            if (b.type === 'text' && b.text) {
              const m = /^PHASE ([1-8])\b:?\s*(.*)$/m.exec(b.text)
              if (m) {
                const n = Number(m[1])
                void update($, run, r =>
                  r && n > r.phase
                    ? { ...r, phase: n, activity: [...r.activity, `Phase ${n}: ${PHASES[n]}`].slice(-80) }
                    : r,
                )
              }
              const rest = firstLine(b.text.replace(/^PHASE [1-8].*$/gm, ''))
              if (rest) void log(clip(rest, 200))
            } else if (b.type === 'tool_use' && b.name) {
              const p = phaseOfPath(str(b.input?.file_path))
              void update($, run, r =>
                r
                  ? {
                      ...r,
                      phase: Math.max(r.phase, p),
                      activity: [...r.activity, describeTool(b.name ?? '', b.input, dir)].slice(-80),
                    }
                  : r,
              )
            }
          }
        }
        if (obj.type === 'result') {
          result = {
            isError: obj.is_error === true || obj.subtype !== 'success',
            text: str(obj.result),
            cost: typeof obj.total_cost_usd === 'number' ? obj.total_cost_usd : undefined,
          }
        }
      },
      ctl,
    )

    if (ctl.isStopped) {
      await update($, run, r => (r ? { ...r, status: "stopped" as const, endedAt: Date.now() } : r))
      return
    }
    const hasBundle = await $.fs.exists(`${dir}/bundle/CLAUDE.md`)
    if (code !== 0 || !hasBundle || result?.isError) {
      const why = result?.isError
        ? result.text || 'the build reported an error'
        : !hasBundle && code === 0
          ? 'the build ended without writing bundle/CLAUDE.md'
          : `claude exited with code ${code ?? 'none'}`
      return fail(`${why}${tail ? `\n${clip(tail, 1500)}` : ''}`)
    }
    let summary = result?.text ?? ''
    if (await $.fs.exists(`${dir}/report.md`)) summary = await $.fs.read(`${dir}/report.md`)
    await update($, run, r =>
      r
        ? {
            ...r,
            status: "built" as const,
            phase: 8,
            endedAt: Date.now(),
            costUsd: result?.cost,
            summary: clip(summary, 8000),
            activity: [...r.activity, 'Bundle built. Preparing the sandbox.'].slice(-80),
          }
        : r,
    )
    await prepareSandbox($)
  } catch (err) {
    await fail(String(err))
  } finally {
    if (buildCtl === ctl) buildCtl = undefined
  }
}

// ---------------------------------------------------------------- sandbox

async function prepareSandbox($: EngineInterface) {
  const r = await read($, run)
  if (!r) return
  const prep = await sh($, 'prepare-sandbox.sh', [r.dir], 120000)
  if (!prep.ok) {
    await update($, run, x => (x ? { ...x, activity: [...x.activity, `Sandbox failed: ${prep.out}`] } : x))
    return
  }
  let counts = { skills: 0, kb: 0 }
  try {
    counts = JSON.parse(lastLine(prep.out)) as typeof counts
  } catch {
    // counts stay zero
  }

  // Keep only MCP servers whose ${VARS} are set here, so one missing secret
  // doesn't stop the whole sandbox session from starting.
  const dropped: string[] = []
  const kept: Record<string, unknown> = {}
  try {
    const envOut = await $.process.run(['/usr/bin/env'])
    const env = new Set(envOut.stdout.split('\n').map(l => l.split('=')[0]))
    const cfg = JSON.parse(await $.fs.read(`${r.dir}/bundle/.mcp.json`)) as {
      mcpServers?: Record<string, unknown>
    }
    for (const [name, server] of Object.entries(cfg.mcpServers ?? {})) {
      const missing = [
        ...JSON.stringify(server).matchAll(/\$\{([A-Za-z_][A-Za-z0-9_]*)(:-[^}]*)?\}/g),
      ]
        .filter(m => !m[2] && !env.has(m[1] ?? ''))
        .map(m => m[1])
      if (missing.length) dropped.push(`${name} (needs ${missing.join(', ')})`)
      else kept[name] = server
    }
  } catch {
    // no or unreadable .mcp.json: the sandbox runs with no MCP servers
  }
  await $.fs.write(
    `${r.dir}/sandbox/.mcp.sandbox.json`,
    JSON.stringify({ mcpServers: kept }, null, 2) + '\n',
  )
  await update($, sandbox, () => ({
    ...EMPTY_SANDBOX,
    sessionId: uuid(),
    skills: counts.skills,
    kb: counts.kb,
    dropped,
    mcp: Object.keys(kept).map(name => ({ name, status: 'not started' })),
    messages: [
      {
        role: 'info',
        text: `Sandbox at ${tilde(r.dir)}/sandbox: ${counts.skills} skills, ${counts.kb} KB files, ${Object.keys(kept).length} MCP servers. Say hello to ${r.role}.`,
      },
    ],
  }))
  await update($, run, x =>
    x ? { ...x, sandboxReady: true, activity: [...x.activity, 'Sandbox ready.'].slice(-80) } : x,
  )
}

function sandboxArgs(dir: string, mode: string, extra: string[]): string[] {
  return [
    "-p",
    '--output-format',
    'stream-json',
    '--verbose',
    '--setting-sources',
    'project,local',
    '--mcp-config',
    `${dir}/sandbox/.mcp.sandbox.json`,
    '--strict-mcp-config',
    '--permission-mode',
    mode,
    ...extra,
  ]
}

async function sendChat($: EngineInterface, opts: Opts, text: string) {
  const msg = text.trim()
  const r = await read($, run)
  const sb = await read($, sandbox)
  if (!msg || !r?.sandboxReady || sb.busy) return
  const add = (m: JdChatMsg) =>
    update($, sandbox, s => ({ ...s, messages: [...s.messages, m].slice(-120) }))
  await update($, sandbox, s => ({
    ...s,
    busy: true,
    draft: '',
    messages: [...s.messages, { role: 'user' as const, text: msg }].slice(-120),
  }))
  chatCtl = { stop: () => undefined, isStopped: false }
  const ctl = chatCtl
  try {
    const bin = await resolveClaude($)
    let gotResult = false
    const { code, tail } = await drain(
      $,
      {
        argv: claudeArgv($, bin, sandboxArgs(
          r.dir,
          opts.sandboxPermissionMode,
          sb.started ? ['--resume', sb.sessionId] : ['--session-id', sb.sessionId],
        )),
        cwd: `${r.dir}/sandbox`,
        input: msg,
      },
      'sandbox',
      (_line, obj) => {
        if (!obj) return
        if (obj.type === 'system' && obj.subtype === 'init') {
          const servers = Array.isArray(obj.mcp_servers)
            ? (obj.mcp_servers as { name?: string; status?: string }[]).map(s => ({
                name: s.name ?? '?',
                status: s.status ?? '?',
              }))
            : undefined
          void update($, sandbox, s => ({ ...s, started: true, mcp: servers ?? s.mcp }))
        } else if (obj.type === 'assistant') {
          for (const b of blocksOf(obj)) {
            if (b.type === 'text' && b.text?.trim()) void add({ role: 'agent', text: b.text.trim() })
            else if (b.type === 'tool_use' && b.name)
              void add({ role: 'tool', text: describeTool(b.name, b.input, `${r.dir}/sandbox`) })
          }
        } else if (obj.type === 'result') {
          gotResult = true
          if (obj.is_error === true || obj.subtype !== 'success')
            void add({ role: 'error', text: str(obj.result) || `The turn ended: ${str(obj.subtype)}` })
        }
      },
      ctl,
    )
    if (ctl.isStopped) await add({ role: 'info', text: 'Stopped.' })
    else if (!gotResult || code !== 0)
      await add({ role: 'error', text: `claude exited with code ${code ?? 'none'}${tail ? `: ${clip(tail, 800)}` : ''}` })
  } catch (err) {
    await add({ role: 'error', text: String(err) })
  } finally {
    if (chatCtl === ctl) chatCtl = undefined
    await update($, sandbox, s => ({ ...s, busy: false }))
  }
}

async function runSetup($: EngineInterface) {
  const r = await read($, run)
  if (!r?.sandboxReady || setupCtl) return
  if (!(await $.fs.exists(`${r.dir}/sandbox/setup.sh`))) {
    await update($, sandbox, s => ({
      ...s,
      messages: [...s.messages, { role: 'info' as const, text: 'This bundle has no setup.sh.' }],
    }))
    return
  }
  setupCtl = { stop: () => undefined, isStopped: false }
  const ctl = setupCtl
  await update($, sandbox, s => ({ ...s, setup: 'running' as const }))
  const { code, tail } = await drain(
    $,
    { argv: ['/bin/bash', 'setup.sh'], cwd: `${r.dir}/sandbox` },
    'setup',
    () => undefined,
    ctl,
  )
  setupCtl = undefined
  const ok = code === 0 && !ctl.isStopped
  await update($, sandbox, s => ({
    ...s,
    setup: ok ? ('ok' as const) : ('failed' as const),
    messages: [
      ...s.messages,
      {
        role: ok ? ('info' as const) : ('error' as const),
        text: `setup.sh ${ok ? 'finished' : `failed (code ${code ?? 'none'})`}. ${clip(tail, 600)}`.trim(),
      },
    ],
  }))
}

// ---------------------------------------------------------------- acceptance

export function parseAcceptance(md: string): JdScenario[] {
  const lines = md.split('\n')
  for (let i = 0; i < lines.length - 1; i++) {
    const head = lines[i] ?? ''
    const sep = lines[i + 1] ?? ''
    if (!head.trim().startsWith('|') || !/^\s*\|[\s:|-]+\|\s*$/.test(sep)) continue
    const cols = cells(head).map(c => c.toLowerCase())
    const at = (re: RegExp) => cols.findIndex(c => re.test(c))
    const task = at(/task|scenario/)
    const skill = at(/skill/)
    if (task < 0 || skill < 0) continue
    const num = at(/^#$|^no\.?$|^id$/)
    const kb = at(/^kb|knowledge/)
    const tools = at(/tool/)
    const covered = at(/cover/)
    const out: JdScenario[] = []
    for (let j = i + 2; j < lines.length; j++) {
      const row = lines[j] ?? ''
      if (!row.trim().startsWith('|')) break
      const c = cells(row)
      const get = (k: number) => (k >= 0 ? (c[k] ?? '') : '')
      if (!get(task)) continue
      out.push({
        n: get(num) || String(out.length + 1),
        task: get(task),
        skills: get(skill),
        kb: get(kb),
        tools: get(tools),
        covered: get(covered),
        status: 'pending',
        reason: '',
      })
    }
    if (out.length) return out
  }
  return []
}

function cells(row: string): string[] {
  const t = row.trim().replace(/^\|/, '').replace(/\|$/, '')
  return t.split('|').map(c => c.trim())
}

function staticCheck(s: JdScenario, skillDirs: Set<string>, kbFiles: string[]): string[] {
  const problems: string[] = []
  const skills = s.skills
    .replace(/`/g, '')
    .split(/[,;+]|\band\b/)
    .map(x => x.trim())
    .filter(x => /^[a-z0-9][a-z0-9-]*$/.test(x) && !['all', 'n/a', 'none', 'na'].includes(x))
  for (const k of skills) if (!skillDirs.has(k)) problems.push(`skill ${k} is not in skills/`)
  for (const tok of s.kb.replace(/`/g, '').split(/[,;\s]+/)) {
    const t = tok.trim()
    if (/^\d{1,2}$/.test(t)) {
      const pre = t.padStart(2, '0')
      if (!kbFiles.some(f => f.startsWith(pre))) problems.push(`no kb file ${pre}-*`)
    } else if (/\.md$/.test(t)) {
      const name = t.split('/').pop() ?? t
      if (!kbFiles.includes(name)) problems.push(`no kb file ${name}`)
    }
  }
  return problems
}

const JUDGE_SYSTEM = `You grade acceptance tests for a specialist AI agent that was built from job descriptions. Each test is one task from the job, run once against the agent in a sandbox.

A scenario passes when the run shows the agent can really handle the task with its bundle: it used the expected skill (or a clearly fitting one), grounded its work in the expected knowledge-base files, chose sensible tools, and produced a concrete, correct, actionable result rather than generic advice. Where the acceptance table marks the task as only partly covered or as a gap, the agent passes if it handles the covered part and names the gap plainly.

It fails if the run errored or timed out, the agent ignored the task, invented tools, files or facts it does not have, or took an outward-facing, billed or destructive action.

Answer with JSON only: {"pass": boolean, "reason": string}, the reason one or two sentences a reviewer can act on.`

async function runOneScenario(
  $: EngineInterface,
  opts: Opts,
  r: JdRun,
  s: JdScenario,
  skillDirs: Set<string>,
  kbFiles: string[],
): Promise<{ pass: boolean; reason: string }> {
  const problems = staticCheck(s, skillDirs, kbFiles)
  const bin = await resolveClaude($)
  const ctl: Ctl = { stop: () => undefined, isStopped: false }
  acceptCtls.add(ctl)
  let timedOut = false
  let finished = false
  void $.clock.sleep(6 * 60 * 1000).then(() => {
    if (!finished) {
      timedOut = true
      ctl.stop()
    }
  })
  const skillsUsed = new Set<string>()
  const kbRead = new Set<string>()
  const toolsUsed = new Set<string>()
  let answer = ''
  let resultError = ''
  const prompt = `Acceptance check #${s.n}. Treat this as a real request from your manager:

"${s.task}"

Work it the way your CLAUDE.md says: pick and load the skill that covers it, read the knowledge-base files it points to, and use your tools where that is safe. Do not take outward-facing, billed or destructive actions and do not wait for approval: describe those steps instead. If part of the task is outside what your bundle covers, say so plainly.

Finish with three lines:
SKILLS_USED: <names>
KB_USED: <files>
TOOLS_USED: <tools, or none>`
  let code: number | null = null
  try {
    const out = await drain(
      $,
      {
        argv: claudeArgv($, bin, sandboxArgs(r.dir, opts.sandboxPermissionMode, [])),
        cwd: `${r.dir}/sandbox`,
        input: prompt,
      },
      `accept #${s.n}`,
      (_l, obj) => {
        if (!obj) return
        if (obj.type === 'assistant') {
          for (const b of blocksOf(obj)) {
            if (b.type === 'text' && b.text) answer += b.text + '\n'
            if (b.type === 'tool_use' && b.name) {
              toolsUsed.add(b.name)
              if (b.name === 'Skill') skillsUsed.add(str(b.input?.skill) || str(b.input?.name))
              const fp = str(b.input?.file_path)
              const sk = /\/\.claude\/skills\/([^/]+)\//.exec(fp)
              if (sk?.[1]) skillsUsed.add(sk[1])
              if (fp.includes('/kb/')) kbRead.add(fp.split('/kb/').pop() ?? fp)
              // Agents often read the KB with cat or grep through Bash.
              for (const m of str(b.input?.command).matchAll(/\bkb\/([\w.-]+\.md)\b/g)) {
                if (m[1]) kbRead.add(m[1])
              }
              for (const m of str(b.input?.command).matchAll(/\.claude\/skills\/([\w-]+)\//g)) {
                if (m[1]) skillsUsed.add(m[1])
              }
            }
          }
        } else if (obj.type === 'result') {
          if (str(obj.result)) answer = str(obj.result)
          if (obj.is_error === true || obj.subtype !== 'success')
            resultError = str(obj.subtype) || 'error'
        }
      },
      ctl,
    )
    code = out.code
  } finally {
    finished = true
    acceptCtls.delete(ctl)
  }
  if (ctl.isStopped && !timedOut) return { pass: false, reason: 'Stopped.' }

  const runStatus = timedOut
    ? 'timed out after 6 minutes'
    : resultError
      ? `ended with ${resultError}`
      : code === 0
        ? 'completed'
        : `claude exited with code ${code ?? 'none'}`
  const judgePrompt = `Task #${s.n}: ${s.task}

What acceptance.md expects:
- Skill: ${s.skills || '(none named)'}
- KB: ${s.kb || '(none named)'}
- Tools: ${s.tools || '(none named)'}
- Covered?: ${s.covered || '(not stated)'}

Bundle check: ${problems.length ? problems.join('; ') : 'every named skill and KB file exists'}

The run ${runStatus}.
Skills it loaded: ${[...skillsUsed].filter(Boolean).join(', ') || 'none'}
KB files it read: ${[...kbRead].join(', ') || 'none'}
Tools it called: ${[...toolsUsed].join(', ') || 'none'}

Its final answer:
${clip(answer.trim(), 9000) || '(no answer)'}`

  let verdict: { pass: boolean; reason: string } | undefined
  try {
    const j = await $.model.complete({
      model: opts.judgeModel,
      system: JUDGE_SYSTEM,
      prompt: judgePrompt,
      maxTokens: 600,
      schema: {
        type: 'object',
        properties: { pass: { type: 'boolean' }, reason: { type: 'string' } },
        required: ['pass', 'reason'],
        additionalProperties: false,
      },
    })
    if (j.isAnswered) {
      const m = /\{[\s\S]*\}/.exec(j.text)
      const v = JSON.parse(m ? m[0] : j.text) as { pass?: unknown; reason?: unknown }
      verdict = { pass: v.pass === true, reason: str(v.reason) }
    }
  } catch {
    verdict = undefined
  }
  if (!verdict) {
    const ok = runStatus === 'completed' && answer.trim() !== '' && skillsUsed.size > 0
    verdict = {
      pass: ok,
      reason: `Judge unavailable; ${ok ? 'the run completed and loaded a skill' : `the run ${runStatus}${skillsUsed.size ? '' : ' and loaded no skill'}`}.`,
    }
  }
  if (problems.length) {
    return { pass: false, reason: `${verdict.reason} Bundle check: ${problems.join('; ')}.`.trim() }
  }
  return verdict
}

async function runAcceptance($: EngineInterface, opts: Opts) {
  const r = await read($, run)
  const ac = await read($, acceptance)
  if (!r?.sandboxReady || ac.running) return
  const path = `${r.dir}/bundle/acceptance.md`
  if (!(await $.fs.exists(path))) {
    await update($, acceptance, () => ({ ...EMPTY_ACCEPTANCE, error: 'This bundle has no acceptance.md.' }))
    return
  }
  const scenarios = parseAcceptance(await $.fs.read(path))
  if (scenarios.length === 0) {
    await update($, acceptance, () => ({
      ...EMPTY_ACCEPTANCE,
      error: 'Found no scenario table in acceptance.md (a table with Task and Skill columns).',
    }))
    return
  }
  await update($, acceptance, () => ({ running: true, scenarios }))
  const skillDirs = new Set(
    (await $.fs.list(`${r.dir}/bundle/skills`).catch(() => []))
      .filter(e => e.kind === "dir")
      .map(e => e.name),
  )
  const kbFiles = (await $.fs.list(`${r.dir}/bundle/kb`).catch(() => [])).map(e => e.name)
  const setOne = (n: string, patch: Partial<JdScenario>) =>
    update($, acceptance, a => ({
      ...a,
      scenarios: a.scenarios.map(x => (x.n === n ? { ...x, ...patch } : x)),
    }))

  let next = 0
  const worker = async () => {
    while (true) {
      const a = await read($, acceptance)
      if (!a.running) return
      const s = scenarios[next++]
      if (!s) return
      await setOne(s.n, { status: 'running', reason: '' })
      try {
        const v = await runOneScenario($, opts, r, s, skillDirs, kbFiles)
        await setOne(s.n, { status: v.pass ? 'pass' : 'fail', reason: v.reason })
      } catch (err) {
        await setOne(s.n, { status: 'fail' as const, reason: String(err) })
      }
    }
  }
  await Promise.all([worker(), worker()])
  const done = await read($, acceptance)
  await update($, acceptance, a => ({
    ...a,
    running: false,
    scenarios: a.scenarios.map(x =>
      x.status === 'pending' || x.status === 'running' ? { ...x, status: 'fail' as const, reason: 'Not run (stopped).' } : x,
    ),
  }))
  const passed = done.scenarios.filter(x => x.status === 'pass').length
  const rows = done.scenarios
    .map(x => `| ${x.n} | ${x.task.replace(/\|/g, '/')} | ${x.status.toUpperCase()} | ${x.reason.replace(/\|/g, '/').replace(/\n/g, ' ')} |`)
    .join('\n')
  await $.fs
    .write(
      `${r.dir}/acceptance-results.md`,
      `# Acceptance results: ${r.role}\n\n${passed} of ${done.scenarios.length} passed (${new Date().toISOString()}).\n\n| # | Task | Result | Why |\n|---|---|---|---|\n${rows}\n`,
    )
    .catch(() => undefined)
}

function stopAcceptance($: EngineInterface) {
  void update($, acceptance, a => ({ ...a, running: false }))
  for (const c of acceptCtls) c.stop()
}

// ---------------------------------------------------------------- approve / discard

async function approve($: EngineInterface, opts: Opts) {
  const r = await read($, run)
  const f = await read($, form)
  const v = await read($, view)
  if (!r || (r.status !== 'built' && r.push?.status !== 'failed') || r.push?.status === 'pushing') return
  const branch = f.branch.trim() || `add-${r.slug}`
  if (/^(main|master|trunk|develop)$/.test(branch) && v.confirm !== 'push-default') {
    await update($, view, x => ({ ...x, confirm: 'push-default' as const }))
    return
  }
  await update($, view, x => ({ ...x, confirm: undefined, note: undefined }))
  await update($, run, x => (x ? { ...x, push: { status: 'pushing' as const, log: `Pushing to ${branch}…`, branch } } : x))
  try {
    let repoPath = r.repoPath
    const repoSpec = f.repo.trim() || repoDefault(opts)
    if (!repoPath || repoSpec !== r.repo) {
      const res = await sh($, 'resolve-repo.sh', [repoSpec, `${expand(opts.stagingRoot)}/.repos`])
      if (!res.ok) throw new Error(res.out)
      repoPath = lastLine(res.out)
    }
    const res = await sh($, 'approve.sh', [repoPath, branch, r.slug, `${r.dir}/bundle`, r.role])
    let info: { sha?: string; url?: string } = {}
    try {
      info = JSON.parse(lastLine(res.out)) as typeof info
    } catch {
      info = {}
    }
    await update($, run, x =>
      x
        ? {
            ...x,
            push: {
              status: res.ok ? ('pushed' as const) : ('failed' as const),
              log: clip(res.out, 4000),
              url: info.url || undefined,
              sha: info.sha,
              branch,
            },
          }
        : x,
    )
    if (res.ok) $.ui.toast(`Pushed ${r.role} to ${branch}`)
  } catch (err) {
    await update($, run, x => (x ? { ...x, push: { status: 'failed' as const, log: String(err), branch } } : x))
  }
}

async function discard($: EngineInterface, opts: Opts) {
  const r = await read($, run)
  const v = await read($, view)
  if (!r) return
  if (v.confirm !== 'discard') {
    await update($, view, x => ({ ...x, confirm: 'discard' as const }))
    return
  }
  buildCtl?.stop()
  chatCtl?.stop()
  setupCtl?.stop()
  stopAcceptance($)
  const root = expand(opts.stagingRoot).replace(/\/+$/, '')
  const safe = r.dir.startsWith(root + '/') && !r.dir.includes('/../') && r.dir.length > root.length + 1
  if (!safe) {
    await setNote($, `Not deleting ${r.dir}: it is outside the staging folder ${root}.`)
    return
  }
  const res = await $.process.run(['/bin/rm', '-rf', r.dir])
  if (res.exitCode !== 0) {
    await setNote($, `Could not delete ${tilde(r.dir)}: ${res.stderr}`)
    return
  }
  raw = []
  await update($, run, () => null)
  await update($, sandbox, () => EMPTY_SANDBOX)
  await update($, acceptance, () => EMPTY_ACCEPTANCE)
  await update($, view, x => ({ ...x, tab: 'build' as const, confirm: undefined, note: `Deleted ${tilde(r.dir)}.` }))
}

// ---------------------------------------------------------------- register

export const register: Register = (on, options) => {
  const opts: Opts = {
    stagingRoot: String(options.stagingRoot ?? '~/jd-to-agent-staging'),
    defaultRepo: String(options.defaultRepo ?? ''),
    buildPermissionMode: String(options.buildPermissionMode ?? 'auto'),
    sandboxPermissionMode: String(options.sandboxPermissionMode ?? 'auto'),
    judgeModel: String(options.judgeModel ?? 'sonnet'),
    openOnSkill: options.openOnSkill !== false,
  }

  on('session.start', async ($, e, next) => {
    home = (await $.env.get('HOME')) ?? ''
    // The panel's own build, sandbox and acceptance runs load this mod too
    // when it is installed for the user: there it stays out of the way.
    isChild = Boolean(await $.env.get('JD_TO_AGENT_CHILD'))
    if (isChild) return next(e)
    // Inside a clone of Agent-Builder, that clone is the default repo.
    try {
      const root = await $.session.root()
      if (await $.fs.exists(`${root}/meta-skill/jd-to-agent/SKILL.md`)) autoRepo = root
    } catch {
      // no project root: the shared repo stays the default
    }
    await $.command.register({
      name: 'jd-to-agent',
      description: 'Open the jd-to-agent panel: job descriptions in, a sandboxed agent bundle out',
    })
    await $.tool.register({
      name: 'fill_panel',
      title: 'Fill the jd-to-agent panel',
      description:
        "Put a role name, job descriptions, a target repo or a branch into the jd-to-agent panel and open it. Each item of `jds` is one posting's full text. Fields left out keep what the panel has. It never starts a build: the user presses Build.",
      searchHint: 'jd-to-agent panel job description fill',
      whenToUse: 'After the jd-to-agent skill opens its panel, to pass on the job descriptions the user gave in chat.',
      inputSchema: {
        type: 'object',
        properties: {
          role: { type: 'string', description: 'The role name, as the user said it.' },
          jds: { type: 'array', items: { type: 'string' }, description: "Each posting's full text, unchanged." },
          repo: { type: 'string', description: 'A local clone path, or owner/repo on GitHub.' },
          branch: { type: 'string', description: 'The branch Approve pushes to.' },
        },
      },
    })
    // A marker file asks for the panel once, at the next load.
    const marker = `${$.plugin.root}/.open-on-load`
    if (await $.fs.exists(marker)) {
      await $.fs.remove(marker)
      await update($, form, f => (f.repo ? f : { ...f, repo: repoDefault(opts) }))
      void $.ui.open({ id: PANE, title: 'jd-to-agent', focus: true })
    }
    // A request file starts one build at the next load: { role, jds, repo?, branch? }.
    const request = `${$.plugin.root}/.build-on-load.json`
    let startRequested = false
    if (await $.fs.exists(request)) {
      try {
        const req = JSON.parse(await $.fs.read(request)) as Partial<JdForm>
        await $.fs.remove(request)
        const jds = Array.isArray(req.jds) ? req.jds.map(String) : []
        if (req.role && jds.length) {
          await update($, form, () => ({
            role: String(req.role),
            jds,
            repo: req.repo ?? repoDefault(opts),
            branch: req.branch ?? '',
          }))
          await update($, view, x => ({ ...x, tab: 'build' as const, help: false }))
          startRequested = true
        }
      } catch {
        // an unreadable request starts nothing
      }
    }
    // A reload or restart ends the children this module started.
    await update($, run, r =>
      r?.status === 'building'
        ? { ...r, status: 'failed' as const, error: 'Interrupted: the panel reloaded or the session restarted. Build again.', endedAt: Date.now() }
        : r?.push?.status === 'pushing'
          ? { ...r, push: { ...r.push, status: 'failed' as const, log: 'Interrupted before the push finished.' } }
          : r,
    )
    await update($, sandbox, s => (s.busy || s.setup === 'running' ? { ...s, busy: false, setup: s.setup === 'running' ? ('failed' as const) : s.setup } : s))
    await update($, acceptance, a =>
      a.running
        ? {
            ...a,
            running: false,
            scenarios: a.scenarios.map(x =>
              x.status === 'running' || x.status === 'pending' ? { ...x, status: 'fail' as const, reason: 'Interrupted.' } : x,
            ),
          }
        : a,
    )
    if (startRequested) {
      void $.ui.open({ id: PANE, title: 'jd-to-agent', focus: true })
      // Runs for the session's life; the hook doesn't wait for it.
      void startBuild($, opts)
    }
    return next(e)
  })

  on('command.run', { command: 'jd-to-agent' }, async $ => {
    if (!home) home = (await $.env.get('HOME')) ?? ''
    await update($, form, f => (f.repo ? f : { ...f, repo: repoDefault(opts) }))
    await $.ui.open({ id: PANE, title: 'jd-to-agent', focus: true })
    return { text: 'jd-to-agent panel opened.' }
  })

  // Invoking the jd-to-agent skill (typed as /jd-to-agent or run by Claude)
  // opens the panel, and Claude hands the panel what was pasted in chat.
  on('skill.prompt', async ($, e, next) => {
    if (isChild || !opts.openOnSkill || !/(^|:)jd-to-agent$/.test(e.skill)) return next(e)
    if (!home) home = (await $.env.get('HOME')) ?? ''
    await update($, form, f => (f.repo ? f : { ...f, repo: repoDefault(opts) }))
    await $.ui.open({ id: PANE, title: 'jd-to-agent', focus: true })
    return { text: SKILL_REDIRECT }
  })

  on('tool.run', { tool: FILL_TOOL }, async ($, e) => {
    const input = e as unknown as { role?: unknown; jds?: unknown; repo?: unknown; branch?: unknown }
    const text = (s: string) => ({ result: { ok: true }, content: [{ type: 'text' as const, text: s }] })
    if ((await read($, run))?.status === 'building') {
      return text('A build is running in the panel, so nothing was changed. Tell the user to wait for it or stop it first.')
    }
    const str = (x: unknown) => (typeof x === 'string' && x.trim() ? x.trim() : undefined)
    const jds = Array.isArray(input.jds) ? input.jds.map(x => String(x ?? '').trim()).filter(Boolean) : []
    const role = str(input.role)
    const repo = str(input.repo)
    const branch = str(input.branch)
    await update($, form, f => ({
      role: role ?? f.role,
      jds: jds.length ? jds : f.jds,
      repo: repo ?? (f.repo || repoDefault(opts)),
      branch: branch ?? f.branch,
    }))
    await update($, view, x => ({ ...x, tab: 'build' as const, help: false, note: undefined }))
    await $.ui.open({ id: PANE, title: 'jd-to-agent', focus: true })
    const f = await read($, form)
    const filled = [
      role && `role "${role}"`,
      jds.length && `${jds.length} job description${jds.length === 1 ? '' : 's'}`,
      repo && `repo ${repo}`,
      branch && `branch ${branch}`,
    ].filter(Boolean)
    const missing = [!f.role.trim() && 'a role name', !f.jds.some(j => j.trim()) && 'a job description'].filter(Boolean)
    return text(
      `${filled.length ? `Put ${filled.join(', ')} in the panel.` : 'Opened the panel; nothing to fill.'}` +
        (missing.length ? ` It still needs ${missing.join(' and ')} before Build.` : ' The user checks it and presses Build.'),
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button, Input, Progress, Code, Markdown, Link } = $.ui.resolve(e)
    const f = await read($, form)
    const r = await read($, run)
    const v = await read($, view)
    const sb = await read($, sandbox)
    const ac = await read($, acceptance)
    await read($, rawTick)

    const building = r?.status === 'building'
    const built = r?.status === 'built'
    const pushed = r?.push?.status === 'pushed'
    const slug = slugOf(f.role) || r?.slug || ''
    const folder = `roles/${slug || '<role-slug>'}/`
    const branch = f.branch.trim() || (slug ? `add-${slug}` : 'add-<role-slug>')
    const repoShown = f.repo.trim() || repoDefault(opts)
    const tab = r?.sandboxReady ? v.tab : 'build'
    const showHelp = v.help ?? !r
    const setView = (patch: Partial<JdView>) => void update($, view, x => ({ ...x, ...patch }))
    const setForm = (patch: Partial<JdForm>) => void update($, form, x => ({ ...x, ...patch }))
    const setJd = (i: number, text: string) =>
      void update($, form, x => ({ ...x, jds: x.jds.map((j, k) => (k === i ? text : j)) }))
    const filledJds = f.jds.filter(j => j.trim() !== '').length

    // ---- small building blocks

    // Not every surface draws Progress (an app gets it only if it asked): fall back to a line.
    const bar = (p: { label: string; value?: number; max?: number; valueText?: string; color?: 'error' | 'success' }) =>
      Progress ? (
        <Progress {...p} />
      ) : (
        <Text dimColor color={p.color}>
          {p.label}
          {p.valueText ? ` · ${p.valueText}` : ''}
        </Text>
      )
    const hint = (text: string) => (
      <Text size="caption" dimColor>
        {text}
      </Text>
    )
    const card = (key: string, title: string, caption: string | undefined, body: RenderChildren, accent?: 'claude' | 'success' | 'error' | 'warning') => (
      <Box key={key} flexDirection="column" gap="sm" borderStyle="round" borderColor={accent ?? 'subtle'} padding="md">
        <Box flexDirection="column" gap="xs">
          <Text size="heading" weight="semibold">
            {title}
          </Text>
          {caption && hint(caption)}
        </Box>
        {body}
      </Box>
    )
    const action = (button: RenderChildren, caption: string) => (
      <Box flexDirection="column" gap="xs">
        {button}
        {hint(caption)}
      </Box>
    )

    // ---- header: what this is, and where you are in the flow

    const step = !r ? 1 : building || r.status !== 'built' ? 2 : pushed ? 5 : 3
    const steps = ['Describe', 'Build', 'Test', 'Ship']
    const header = (
      <Box flexDirection="column" gap="sm">
        <Box flexDirection="row" justifyContent="space-between" alignItems="center">
          <Text size="title" weight="bold">
            JD → Agent
          </Text>
          <Button key="help" plain label={showHelp ? 'Hide help' : 'How it works'} onPress={() => setView({ help: !showHelp })} />
        </Box>
        {hint('Turn job postings into a specialist agent, test it, then ship it to the repo.')}
        <Box flexDirection="row" gap="sm" flexWrap="wrap">
          {steps.map((name, i) => {
            const n = i + 1
            const done = n < step || (n === 4 && pushed)
            const current = n === step || (n === 4 && step === 3)
            return (
              <Text
                key={`step-${n}`}
                color={done ? 'success' : current ? 'claude' : undefined}
                dimColor={!done && !current}
                weight={current ? 'semibold' : 'regular'}
              >
                {done ? '✓' : `${n}`} {name}
                {n < 4 ? '  ›' : ''}
              </Text>
            )
          })}
        </Box>
      </Box>
    )

    const help =
      showHelp &&
      card(
        'how',
        'How it works',
        undefined,
        <Box flexDirection="column" gap="xs">
          <Text>
            <Text weight="semibold">1 Describe.</Text> Name the role and paste one or more job postings for it.
          </Text>
          <Text>
            <Text weight="semibold">2 Build.</Text> The jd-to-agent skill researches the role and writes a bundle (knowledge
            base, skills, tool map, MCP config) into a staging folder on this Mac. The repo is not touched.
          </Text>
          <Text>
            <Text weight="semibold">3 Test.</Text> In the Sandbox, chat with the new agent and run the scenarios in its
            acceptance.md. Each gets a pass or fail.
          </Text>
          <Text>
            <Text weight="semibold">4 Ship.</Text> Approve pushes the bundle to {folder} on your branch. Discard deletes the
            staging folder instead.
          </Text>
        </Box>,
      )

    const tabs = r?.sandboxReady && (
      <Box flexDirection="row" gap="xs">
        <Button key="tab-build" label="Build" variant={tab === 'build' ? 'primary' : 'secondary'} onPress={() => setView({ tab: 'build' })} />
        <Button
          key="tab-sandbox"
          label="Sandbox"
          variant={tab === 'sandbox' ? 'primary' : 'secondary'}
          onPress={() => setView({ tab: 'sandbox' })}
        />
      </Box>
    )

    // ---- ship card (both tabs, once something is staged)

    const ship =
      r &&
      !building &&
      card(
        'ship',
        pushed ? 'Shipped' : 'Ship it',
        built
          ? 'Happy with the sandbox? Push it. Not happy? Discard it, or change the postings and build again.'
          : 'This build did not finish. Discard the staging folder, or fix the inputs and build again.',
        <Box flexDirection="column" gap="md">
          {v.confirm === 'push-default' && (
            <Text color="warning">{branch} looks like the default branch. Press Approve again to push straight to it.</Text>
          )}
          {v.confirm === 'discard' && (
            <Text color="warning">This deletes {tilde(r.dir)} and everything in it. It can't be undone.</Text>
          )}
          {(built || r.push?.status === 'failed') &&
            action(
              <Button
                key="approve"
                variant="primary"
                label={
                  r.push?.status === 'pushing'
                    ? 'Pushing…'
                    : v.confirm === 'push-default'
                      ? `Yes, push to ${branch}`
                      : pushed
                        ? 'Push again'
                        : 'Approve and push'
                }
                onPress={() => void approve($, opts)}
              />,
              `Commits the bundle as ${folder} on branch ${branch} of ${tilde(expand(repoShown))} and pushes it. Change the branch under "Where it goes" on the Build tab.`,
            )}
          {action(
            <Box flexDirection="row" gap="xs">
              <Button key="discard" label={v.confirm === 'discard' ? 'Yes, delete it' : 'Discard'} onPress={() => void discard($, opts)} />
              {v.confirm && <Button key="cancel-confirm" label="Cancel" onPress={() => setView({ confirm: undefined })} />}
            </Box>,
            `Stops anything still running and deletes ${tilde(r.dir)}. The repo is not touched.`,
          )}
          {r.push && (
            <Box flexDirection="column" gap="xs">
              <Text color={pushed ? 'success' : r.push.status === 'failed' ? 'error' : undefined} weight="semibold">
                {pushed
                  ? `✓ Pushed ${r.push.sha?.slice(0, 7) ?? ''} to ${r.push.branch ?? branch}`
                  : r.push.status === 'failed'
                    ? '✕ Push failed'
                    : 'Pushing…'}
              </Text>
              {r.push.url && <Link key="open-compare" href={r.push.url} label="Open a pull request on GitHub →" />}
              <Code source={r.push.log} language="text" wrap="wrap" />
            </Box>
          )}
        </Box>,
        pushed ? 'success' : undefined,
      )

    const rawBlock = r && (
      <Box flexDirection="column" gap="xs">
        <Button
          key="toggle-raw"
          plain
          label={v.showRaw ? 'Hide raw output' : 'Show raw output'}
          onPress={async () => {
            const turningOn = !v.showRaw
            if (turningOn && raw.length === 0 && (await $.fs.exists(`${r.dir}/build.log`))) {
              const st = await $.fs.stat(`${r.dir}/build.log`)
              const offset = Math.max(0, st.size - 200000)
              const text = await $.fs.read(`${r.dir}/build.log`, { offset, length: st.size - offset })
              raw = text.split('\n').filter(Boolean).slice(-600).map(l => `[build.log] ${clip(l, 2000)}`)
            }
            await update($, view, x => ({ ...x, showRaw: !x.showRaw }))
          }}
        />
        {v.showRaw &&
          (raw.length === 0 ? (
            hint('No raw output yet.')
          ) : (
            <Code source={raw.slice(-250).join('\n').slice(-90000)} language="text" wrap="truncate-end" />
          ))}
      </Box>
    )

    // ================================================================ sandbox tab

    if (tab === 'sandbox' && r) {
      const passed = ac.scenarios.filter(x => x.status === 'pass').length
      const failed = ac.scenarios.filter(x => x.status === 'fail').length
      const done = passed + failed
      const mcpUp = sb.mcp.filter(m => m.status === 'connected').length
      const chatted = sb.messages.some(m => m.role === 'user')
      const suggestions = [
        'Who are you, and what can you do for me?',
        'Walk me through your skills and when you would use each.',
        'Pick a typical task from your job and do it, step by step.',
      ]
      return (
        <Box flexDirection="column" gap="md" padding="md">
          {header}
          {tabs}
          {help}

          {card(
            'about-sandbox',
            `Talk to ${r.role}`,
            "A separate Claude session that loads only this agent's CLAUDE.md, skills, knowledge base and MCP servers. Your own settings and skills are left out, so you see the agent as built.",
            <Box flexDirection="column" gap="sm">
              <Text>
                <Text weight="semibold">{sb.skills}</Text> skills · <Text weight="semibold">{sb.kb}</Text> KB files ·{' '}
                <Text weight="semibold">{sb.mcp.length}</Text> MCP servers
                {sb.started && sb.mcp.length > 0 ? ` (${mcpUp} connected)` : ''}
              </Text>
              {sb.started && sb.mcp.some(m => m.status !== 'connected') &&
                hint(`Not connected: ${sb.mcp.filter(m => m.status !== 'connected').map(m => `${m.name} (${m.status})`).join(', ')}`)}
              {sb.dropped.length > 0 && (
                <Text size="caption" color="warning">
                  Left out until their keys are set: {sb.dropped.join(', ')}
                </Text>
              )}
              <Box flexDirection="row" gap="sm" flexWrap="wrap">
                {action(
                  <Button
                    key="setup"
                    label={sb.setup === 'running' ? 'setup.sh running…' : sb.setup === 'ok' ? 'Run setup.sh again' : 'Run setup.sh'}
                    onPress={() => void runSetup($)}
                  />,
                  "Installs the CLIs and local MCP servers the bundle needs. Run it if a tool or server won't start.",
                )}
                {action(
                  <Button
                    key="new-chat"
                    label="New chat"
                    onPress={() =>
                      void update($, sandbox, s => ({
                        ...s,
                        sessionId: uuid(),
                        started: false,
                        messages: [{ role: 'info' as const, text: 'New conversation.' }],
                      }))
                    }
                  />,
                  'Starts over with an empty conversation.',
                )}
              </Box>
            </Box>,
          )}

          <Box key="chat" flexDirection="column" gap="sm" borderStyle="round" borderColor="subtle" padding="md">
            {!chatted && (
              <Box flexDirection="column" gap="xs">
                {hint('Not sure what to ask? Try one of these:')}
                {suggestions.map((q, i) => (
                  <Button key={`sug-${i}`} plain label={`→ ${q}`} onPress={() => void sendChat($, opts, q)} />
                ))}
              </Box>
            )}
            {sb.messages.slice(-40).map((m, i) =>
              m.role === 'user' ? (
                <Box key={`msg-${i}`} alignSelf="flex-end" borderStyle="round" borderColor="claude" paddingX="sm" paddingY="xs">
                  <Text>{m.text}</Text>
                </Box>
              ) : m.role === 'agent' ? (
                <Box key={`msg-${i}`} flexDirection="column" gap="xs">
                  <Text size="caption" weight="semibold" color="claude">
                    {r.role}
                  </Text>
                  <Markdown text={m.text} />
                </Box>
              ) : (
                <Text
                  key={`msg-${i}`}
                  size="caption"
                  dimColor={m.role !== 'error'}
                  color={m.role === 'error' ? 'error' : undefined}
                >
                  {m.role === 'tool' ? `↳ ${m.text}` : m.text}
                </Text>
              ),
            )}
            {sb.busy && (
              <Box flexDirection="row" gap="sm" alignItems="center">
                {bar({ label: `${r.role} is working…` })}
                <Button key="stop-chat" plain label="Stop" onPress={() => chatCtl?.stop()} />
              </Box>
            )}
            <Input
              key="chat"
              rows={3}
              placeholder={`Message ${r.role}…`}
              value={sb.draft}
              submitLabel="Send"
              onInput={text => void update($, sandbox, s => ({ ...s, draft: text }))}
              onSubmit={text => void sendChat($, opts, text)}
            />
          </Box>

          {card(
            'acceptance',
            'Acceptance check',
            "Gives each task in the bundle's acceptance.md to the agent in a fresh session. A grader then marks it pass or fail and says why. Runs two at a time.",
            <Box flexDirection="column" gap="sm">
              <Box flexDirection="row" gap="sm">
                {ac.running ? (
                  <Button key="stop-accept" label="Stop" onPress={() => stopAcceptance($)} />
                ) : (
                  <Button
                    key="run-accept"
                    variant="primary"
                    label={ac.scenarios.length ? 'Run all again' : 'Run acceptance scenarios'}
                    onPress={() => void runAcceptance($, opts)}
                  />
                )}
              </Box>
              {ac.error && <Text color="error">{ac.error}</Text>}
              {ac.scenarios.length > 0 &&
                bar({
                  label: ac.running ? 'Running scenarios' : 'Scenarios',
                  value: done,
                  max: ac.scenarios.length,
                  valueText: `${passed} passed · ${failed} failed · ${ac.scenarios.length} total`,
                  color: failed > 0 ? 'error' : 'success',
                })}
              {ac.scenarios.map(s => (
                <Box key={`sc-${s.n}`} flexDirection="row" gap="sm">
                  <Text
                    weight="bold"
                    mono
                    color={s.status === 'pass' ? 'success' : s.status === 'fail' ? 'error' : s.status === 'running' ? 'claude' : undefined}
                    dimColor={s.status === 'pending'}
                  >
                    {s.status === 'pass' ? 'PASS' : s.status === 'fail' ? 'FAIL' : s.status === 'running' ? ' ·· ' : ' -- '}
                  </Text>
                  <Box flexDirection="column" flexShrink={1}>
                    <Text>
                      <Text dimColor>#{s.n}</Text> {clip(s.task, 180)}
                    </Text>
                    {s.reason && hint(s.reason)}
                  </Box>
                </Box>
              ))}
            </Box>,
          )}

          {ship}
          {rawBlock}
        </Box>
      )
    }

    // ================================================================ build tab

    const phaseRows = PHASES.slice(1).map((name, i) => {
      const n = i + 1
      const at = r?.phase ?? 0
      const isDone = built || n < at
      const isNow = building && n === Math.max(1, at)
      return (
        <Text
          key={`ph-${n}`}
          color={isDone ? 'success' : isNow ? 'claude' : undefined}
          dimColor={!isDone && !isNow}
          weight={isNow ? 'semibold' : 'regular'}
        >
          {isDone ? '✓' : isNow ? '●' : '○'} {name}
        </Text>
      )
    })

    const status =
      r &&
      card(
        'status',
        building
          ? `Building ${r.role}…`
          : built
            ? `✓ ${r.role} is built`
            : r.status === 'stopped'
              ? 'Build stopped'
              : 'Build failed',
        building
          ? 'Runs in the background, so you can keep chatting. Phases tick off as the skill writes each part of the bundle.'
          : built
            ? 'Next: try the agent in the Sandbox.'
            : undefined,
        <Box flexDirection="column" gap="sm">
          {bar({
            label: building ? `Phase ${Math.max(1, r.phase)} of 8` : built ? 'All 8 phases done' : `Stopped at phase ${r.phase} of 8`,
            value: built ? 8 : r.phase,
            max: 8,
            valueText: `${elapsed(r.startedAt, r.endedAt)}${r.costUsd !== undefined ? ` · $${r.costUsd.toFixed(2)}` : ''}`,
            color: r.status === 'failed' ? 'error' : built ? 'success' : undefined,
          })}
          {!built && <Box flexDirection="column">{phaseRows}</Box>}
          {r.error && <Code source={r.error} language="text" wrap="wrap" />}
          {(building || !built) && r.activity.length > 0 && (
            <Box flexDirection="column" gap="xs">
              <Text size="caption" weight="semibold" dimColor>
                LATEST ACTIVITY
              </Text>
              {r.activity.slice(building ? -8 : -4).map((a, i) => (
                <Text key={`act-${i}`} size="caption" mono dimColor wrap="truncate-end">
                  {a}
                </Text>
              ))}
            </Box>
          )}
          {built && r.sandboxReady && (
            <Button key="go-sandbox" variant="primary" label="Open the sandbox →" onPress={() => setView({ tab: 'sandbox' })} />
          )}
          {built && r.summary && (
            <Box flexDirection="column" gap="xs">
              <Button key="toggle-report" plain label={v.report ? 'Hide build report' : 'Show build report'} onPress={() => setView({ report: !v.report })} />
              {v.report && <Markdown text={r.summary} />}
            </Box>
          )}
          {hint(`Staging folder: ${tilde(r.dir)}`)}
        </Box>,
        building ? 'claude' : built ? 'success' : r.status === 'failed' ? 'error' : undefined,
      )

    return (
      <Box flexDirection="column" gap="md" padding="md">
        {header}
        {tabs}
        {help}
        {status}

        {card(
          'role',
          'The role',
          `The job title the agent will do. It also names the folder: ${folder}`,
          <Input
            key="role"
            placeholder="e.g. Android SDET"
            value={f.role}
            onInput={text => setForm({ role: text })}
            onSubmit={text => setForm({ role: text })}
          />,
        )}

        {card(
          'jds',
          `Job descriptions${filledJds ? ` · ${filledJds}` : ''}`,
          'Paste each posting in its own box. Two or more postings for the same role give a less company-specific agent; with just one, the skill looks up similar postings itself.',
          <Box flexDirection="column" gap="sm">
            {f.jds.map((jd, i) => (
              <Box key={`jd-box-${i}`} flexDirection="column" gap="xs">
                <Box flexDirection="row" justifyContent="space-between" alignItems="center">
                  <Text size="caption" weight="semibold" dimColor>
                    POSTING {i + 1}
                    {jd.trim() ? ` · ${jd.trim().split(/\s+/).length} words` : ''}
                  </Text>
                  {f.jds.length > 1 && (
                    <Button
                      key={`jd-remove-${i}`}
                      label="Remove"
                      plain
                      onPress={() => void update($, form, x => ({ ...x, jds: x.jds.filter((_, k) => k !== i) }))}
                    />
                  )}
                </Box>
                <Input
                  key={`jd-${i}`}
                  rows={8}
                  placeholder="Paste the whole posting: title, responsibilities, requirements, tools…"
                  value={jd}
                  onInput={text => setJd(i, text)}
                  onSubmit={text => setJd(i, text)}
                />
              </Box>
            ))}
            <Button key="jd-add" plain label="+ Add another posting" onPress={() => void update($, form, x => ({ ...x, jds: [...x.jds, ''] }))} />
          </Box>,
        )}

        {card(
          'target',
          'Where it goes',
          v.target
            ? 'Used only when you press Approve. Nothing is pushed before that.'
            : `${folder} on branch ${branch} of ${tilde(expand(repoShown))}. Nothing is pushed until you approve.`,
          <Box flexDirection="column" gap="sm">
            {v.target && (
              <Box flexDirection="column" gap="sm">
                <Input
                  key="repo"
                  label="Repo"
                  placeholder={repoDefault(opts)}
                  value={f.repo}
                  onInput={text => setForm({ repo: text })}
                  onSubmit={text => setForm({ repo: text })}
                />
                {hint('A folder on this Mac, or owner/repo on GitHub.')}
                <Input
                  key="branch"
                  label="Branch"
                  placeholder={slug ? `add-${slug}` : 'add-<role-slug>'}
                  value={f.branch}
                  onInput={text => setForm({ branch: text })}
                  onSubmit={text => setForm({ branch: text })}
                />
                {hint('Created if it does not exist. Leave it blank for the default.')}
              </Box>
            )}
            <Button key="toggle-target" plain label={v.target ? 'Done' : 'Change repo or branch'} onPress={() => setView({ target: !v.target })} />
          </Box>,
        )}

        {v.note && <Text color="warning">{v.note}</Text>}
        {building
          ? action(
              <Button key="stop-build" label="Stop build" onPress={() => buildCtl?.stop()} />,
              'Stops the build. What it has written so far stays in the staging folder.',
            )
          : action(
              <Button key="build" variant="primary" label={r ? 'Build again' : 'Build the agent'} onPress={() => void startBuild($, opts)} />,
              r
                ? 'Rebuilds from the postings above into the same staging folder, replacing the last build.'
                : 'Runs the jd-to-agent skill in the background. It researches the role, so expect it to take a while. You can keep chatting.',
            )}

        {ship}
        {rawBlock}
      </Box>
    )
  })
}
