export type JdForm = {
  role: string
  repo: string
  branch: string
  jds: string[]
}

export type JdPush = {
  status: 'pushing' | 'pushed' | 'failed'
  log: string
  url?: string
  sha?: string
  branch?: string
}

export type JdRun = {
  status: 'building' | 'built' | 'failed' | 'stopped'
  /** The staging folder of this run, absolute. */
  dir: string
  slug: string
  role: string
  /** What the person typed as the repo. */
  repo: string
  /** The local clone the build read and Approve pushes from. */
  repoPath: string
  phase: number
  activity: string[]
  startedAt: number
  endedAt?: number
  costUsd?: number
  error?: string
  summary?: string
  sandboxReady: boolean
  push?: JdPush
}

export type JdView = {
  tab: 'build' | 'sandbox'
  showRaw: boolean
  confirm?: 'discard' | 'push-default'
  note?: string
  /** "How it works" open; absent, open until the first build. */
  help?: boolean
  /** The build report open. */
  report?: boolean
  /** The repo and branch fields open. */
  target?: boolean
}

export type JdChatMsg = {
  role: 'user' | 'agent' | 'tool' | 'error' | 'info'
  text: string
}

export type JdSandbox = {
  sessionId: string
  started: boolean
  busy: boolean
  messages: JdChatMsg[]
  draft: string
  mcp: { name: string; status: string }[]
  dropped: string[]
  skills: number
  kb: number
  setup?: 'running' | 'ok' | 'failed'
}

export type JdScenario = {
  n: string
  task: string
  skills: string
  kb: string
  tools: string
  covered: string
  status: 'pending' | 'running' | 'pass' | 'fail'
  reason: string
}

export type JdAcceptance = {
  running: boolean
  scenarios: JdScenario[]
  error?: string
}

declare module 'claude-code' {
  interface PluginState {
    'jd-to-agent-panel': {
      form: Shaped<JdForm>
      run: Shaped<JdRun | null>
      view: Shaped<JdView>
      sandbox: Shaped<JdSandbox>
      acceptance: Shaped<JdAcceptance>
      rawTick: number
    }
  }
}
