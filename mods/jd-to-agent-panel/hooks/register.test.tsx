import { expect, test } from 'claude-code/testing'

import { parseAcceptance } from './register'

const PANE = {
  plugin: 'jd-to-agent-panel',
  component: 'Pane',
  requestId: 'jd-to-agent',
  props: {
    title: 'jd-to-agent',
    isFocused: true,
    bodyColumns: 80,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 60 },
    view: {},
  },
} as const

const ACCEPTANCE = `# Acceptance: Android SDET

Tasks taken from the postings' responsibilities.

| # | Task from the JD (posting) | Skill | KB | Tools | Covered? |
|---|---|---|---|---|---|
| 1 | Build automation with Espresso (Okta) | android-ui-test-authoring | 02, 03, 04 | atk \`gradle_test\` | Yes |
| 2 | Define the test strategy (Okta, Otter) | android-test-strategy-and-planning, android-test-framework-design | 06, 07 | Atlassian MCP | Yes |
| 11 | REST API testing (Apple MapKit) | android-test-strategy-and-planning | 07, 06 | MockWebServer | Partly: KB only |

## Core items coverage
| Core item | KB | Tool map | Task # |
|---|---|---|---|
| Kotlin | 13 | library | 1 |
`

test('acceptance.md: the scenario table is read, the coverage table is not', async () => {
  const s = parseAcceptance(ACCEPTANCE)
  expect(s.length).toBe(3)
  expect(s[0]?.n).toBe('1')
  expect(s[1]?.skills).toBe('android-test-strategy-and-planning, android-test-framework-design')
  expect(s[2]?.n).toBe('11')
  expect(s[2]?.covered).toBe('Partly: KB only')
  expect(s[2]?.status).toBe('pending')
})

test('the panel takes a role, job descriptions and a branch, on each surface', async ($, on) => {
  on('command.register', () => ({ value: { command: 'jd-to-agent' } }))
  on('tool.register', () => ({ value: { tool: 'mcp__jd-to-agent-panel__fill_panel' } }))
  on('session.root', () => ({ value: '/work/elsewhere' }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? '/Users/test' : undefined }))
  on('fs.exists', () => ({ value: false }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    await ui.input({ key: 'role', text: 'Data Platform Engineer', kind: 'change' })
    expect((await ui.find({ type: 'Text', text: /roles\/data-platform-engineer\// }))?.text).toContain('roles/data-platform-engineer/')

    // Build with no job description says what is missing and starts nothing.
    await ui.press({ key: 'build' })
    expect((await ui.find({ type: 'Text', text: /job description/ }))?.text).toBe(
      'Paste at least one job description.',
    )

    await ui.press({ key: 'jd-add' })
    expect(await ui.find({ key: 'jd-1' })).toBeDefined()
    await ui.press({ key: 'jd-remove-1' })
    expect(await ui.find({ key: 'jd-1' })).toBeUndefined()

    // No run yet: no sandbox tab, no Approve, no Discard.
    expect(await ui.find({ key: 'tab-sandbox' })).toBeUndefined()
    expect(await ui.find({ key: 'approve' })).toBeUndefined()
    expect(await ui.find({ key: 'discard' })).toBeUndefined()
    await ui.unmount()
  }
})

test('a build cut off by a reload reads as interrupted', async ($, on) => {
  on('command.register', () => ({ value: { command: 'jd-to-agent' } }))
  on('tool.register', () => ({ value: { tool: 'mcp__jd-to-agent-panel__fill_panel' } }))
  on('session.root', () => ({ value: '/work/elsewhere' }))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? '/Users/test' : undefined }))
  on('fs.exists', () => ({ value: false }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  // What the previous load wrote: a build still marked as running.
  let stored: unknown = {
    shape: 'run-1',
    value: {
      status: 'building',
      dir: '/Users/test/jd-to-agent-staging/x-1',
      slug: 'x',
      role: 'X',
      repo: '~/r',
      repoPath: '/Users/test/r',
      phase: 3,
      activity: [],
      startedAt: 0,
      sandboxReady: false,
    },
  }
  let version = 1
  on('state.get', (_, e, next) => (e.key === 'run' ? { value: { value: stored, version } } : next(e)))
  on('state.set', (_, e, next) => {
    if (e.key !== 'run') return next(e)
    stored = e.value
    version += 1
    return { value: { isSet: true, version } }
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /^Build failed$/ }))?.text).toBe('Build failed')
  expect(await ui.find({ key: 'discard' })).toBeDefined()
  await ui.unmount()
})

test('a finished build draws the sandbox, scenarios and ship card', async ($, on) => {
  on('command.register', () => ({ value: { command: 'jd-to-agent' } }))
  on('tool.register', () => ({ value: { tool: 'mcp__jd-to-agent-panel__fill_panel' } }))
  on('session.root', () => ({ value: '/work/elsewhere' }))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? '/Users/test' : undefined }))
  on('fs.exists', () => ({ value: false }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  const stored: Record<string, unknown> = {
    run: {
      shape: 'run-1',
      value: {
        status: 'built',
        dir: '/Users/test/jd-to-agent-staging/x-1',
        slug: 'x',
        role: 'X Engineer',
        repo: '~/r',
        repoPath: '/Users/test/r',
        phase: 8,
        activity: ['Sandbox ready.'],
        startedAt: 0,
        endedAt: 60000,
        costUsd: 1.5,
        summary: '# Report',
        sandboxReady: true,
      },
    },
    view: { shape: 'view-1', value: { tab: 'sandbox', showRaw: false } },
    sandbox: {
      shape: 'sandbox-1',
      value: {
        sessionId: 's',
        started: true,
        busy: false,
        messages: [
          { role: 'user', text: 'hi' },
          { role: 'tool', text: 'Read kb/00-index.md' },
          { role: 'agent', text: 'Hello **there**' },
        ],
        draft: '',
        mcp: [{ name: 'github', status: 'failed' }],
        dropped: ['jira (needs JIRA_TOKEN)'],
        skills: 3,
        kb: 4,
      },
    },
    acceptance: {
      shape: 'acceptance-1',
      value: {
        running: false,
        scenarios: [
          { n: '1', task: 'Do a thing', skills: 'a', kb: '01', tools: '', covered: 'Yes', status: 'pass', reason: 'Good.' },
          { n: '2', task: 'Do another', skills: 'b', kb: '02', tools: '', covered: 'Yes', status: 'fail', reason: 'Bad.' },
        ],
      },
    },
  }
  on('state.get', (_, e, next) => (e.key in stored ? { value: { value: stored[e.key], version: 1 } } : next(e)))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect(await ui.find({ key: 'tab-sandbox' })).toBeDefined()
    expect(await ui.find({ key: 'run-accept' })).toBeDefined()
    expect(await ui.find({ key: 'approve' })).toBeDefined()
    expect(await ui.find({ key: 'discard' })).toBeDefined()
    expect((await ui.find({ type: 'Text', text: /^PASS$/ }))?.text).toBe('PASS')
    expect((await ui.find({ type: 'Text', text: /JIRA_TOKEN/ }))?.text).toContain('jira')
    await ui.unmount()
  }
})

test('invoking the skill opens the panel, and Claude fills it from chat', async ($, on) => {
  on('command.register', () => ({ value: { command: 'jd-to-agent' } }))
  on('tool.register', () => ({ value: { tool: 'mcp__jd-to-agent-panel__fill_panel' } }))
  on('session.root', () => ({ value: '/work/Agent-Builder' }))
  on('skill.prompt', (_, e) => ({ text: e.text }))
  on('env.get', (_, e) => ({ value: e.name === 'HOME' ? '/Users/test' : undefined }))
  on('fs.exists', (_, e) => ({ value: e.path === '/work/Agent-Builder/meta-skill/jd-to-agent/SKILL.md' }))
  const opened: string[] = []
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  // Another skill passes through untouched.
  expect((await $.skill.prompt({ skill: 'commit', text: 'commit text' })).text).toBe('commit text')
  expect(opened.length).toBe(0)

  const redirected = await $.skill.prompt({ skill: 'jd-to-agent', text: 'the whole skill' })
  expect(redirected.text).toContain('panel is now open')
  expect(redirected.text).toContain('mcp__jd-to-agent-panel__fill_panel')
  expect(opened).toEqual(['jd-to-agent'])

  const filled = await $.tool.call({
    tool: 'mcp__jd-to-agent-panel__fill_panel',
    role: 'Site Reliability Engineer',
    jds: ['Posting one text', 'Posting two text'],
  } as never)
  expect(JSON.stringify(filled)).toContain('2 job descriptions')

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ key: 'jd-1' })).toBeDefined()
  // The clone the session runs in is the default repo.
  expect(JSON.stringify(await ui.find({ type: 'Text', text: /Agent-Builder/ }))).toContain('/work/Agent-Builder')
  await ui.unmount()
})
