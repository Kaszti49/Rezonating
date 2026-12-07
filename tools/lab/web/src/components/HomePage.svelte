<script lang="ts">
  // Home: one connect button that becomes the dashboard. Nothing is typed in here: the health comes from the node and the
  // server, the results from the experiment notes. Simulated data always says SIMULATION.
  import { onMount, tick } from 'svelte';
  import { api, type ConnectRequest } from '../lib/api';
  import { app } from '../lib/store.svelte';
  import type { PortInfo } from '../lib/types';
  import { locateApi, REASON_TEXT, walkAgreement, walkerPace } from '../lib/locate';
  import { deviceChecks, homeApi, reducedMotion, sidedScore, sideTest, type ExperimentResult } from '../lib/home';
  import Core from './home/Core.svelte';
  import Counter from './home/Counter.svelte';
  import HeatMap from './home/HeatMap.svelte';
  import ResultsTile from './home/ResultsTile.svelte';
  import VibrationLine from './home/VibrationLine.svelte';
  import LocateRadar from './LocateRadar.svelte';

  interface Props {
    onGo: (path: string) => void;
    groups: { name: string; pages: { path: string; label: string }[] }[];
  }
  let { onGo, groups }: Props = $props();

  type Phase = 'idle' | 'busy' | 'live';
  let phase = $state<Phase>('idle');
  let node = $state.raw<PortInfo | null>(null);
  let message = $state('');
  let menu = $state(false);
  let details = $state(false);
  let presenting = $state(false);
  let results = $state.raw<ExperimentResult[] | null>(null);
  let resultsFailed = $state(false);

  const link = $derived(app.connection?.state ?? 'disconnected');
  const sim = $derived(app.connection?.embedded_sim === true || app.connection?.link === 'sim' || (app.hello?.node_id ?? '').includes('sim'));
  const checks = $derived(deviceChecks(app.status, app.locate));
  const passed = $derived(checks.filter((c) => c.state === 'ok').length);
  /** Checks with an answer: "not set yet" is no failure, so it is not in the ring. */
  const known = $derived(checks.filter((c) => c.state !== 'wait').length);
  const [sidedRight, sided] = $derived(sidedScore(sideTest(results)));
  const accuracy = $derived(sided ? Math.round((100 * sidedRight) / sided) : null);
  const testPeople = $derived(sideTest(results)?.people ?? null);
  const inSample = $derived(sideTest(results)?.in_sample ?? false);
  const warned = $derived(checks.filter((c) => c.state === 'warn').length);
  const raw = $derived(app.status?.streams.find((s) => s.name === 'adc_raw') ?? null);
  const rate = $derived(raw?.rate_hz_fit ?? raw?.rate_hz_status ?? 0);
  const steps = $derived(app.locateSteps);
  const last = $derived(steps.length ? steps[steps.length - 1] : null);
  const sides = $derived(app.locate?.sides ?? { left: 0, right: 0, same: 0 });
  /** The walk's side once two of its last three steps agree, else the last step's. */
  const shown = $derived(last ? (last.walk_steps >= 2 && last.walk_side !== 'same' ? last.walk_side : last.side) : null);
  const why = $derived(last ? [walkAgreement(steps), `last step ${REASON_TEXT[last.reason]}`].filter(Boolean).join(' · ') : '');
  const swapped = $derived(app.locate?.swap_sides ?? false);
  const total = $derived(sides.left + sides.right + sides.same);

  /** Change the layout as one morph: the ring moves from the middle into its tile (View Transitions; else at once). */
  function morph(to: Phase): void {
    if (phase === to) return;
    const apply = async (): Promise<void> => {
      phase = to;
      await tick();
    };
    if (!document.startViewTransition || reducedMotion()) {
      void apply();
      return;
    }
    const t = document.startViewTransition(apply);
    // a newer morph replaces this one: that is no error
    t.ready.catch(() => {});
    t.finished.catch(() => {});
  }

  // Follow the link: already connected when the page opens (a short look at the ring first), or lost while it is open.
  let opened = false;
  $effect(() => {
    const s = link;
    if (s === 'connected') {
      const wait = opened ? 250 : 900;
      opened = true;
      const t = window.setTimeout(() => morph('live'), wait);
      if (phase === 'idle') morph('busy');
      return () => window.clearTimeout(t);
    }
    if (s === 'connecting') morph('busy');
    else if (s === 'disconnected') morph('idle');
    return undefined;
  });

  async function lookForNode(): Promise<void> {
    if (link === 'connected' || link === 'connecting' || document.hidden) return;
    try {
      node = (await api.ports()).ports.find((p) => p.is_node) ?? null;
      if (node) message = '';
    } catch {
      node = null;
    }
  }

  async function go(req: ConnectRequest): Promise<void> {
    message = '';
    morph('busy');
    const err = await app.run('connect', () => api.connect({ ...req, start: true }), true);
    if (err) {
      message = err.message;
      morph('idle');
    }
  }

  async function connect(): Promise<void> {
    if (phase !== 'idle') return;
    await lookForNode();
    if (node) await go({ kind: 'serial', url: node.device });
    else message = 'No device found. Plug its USB cable in, or start the simulation.';
  }

  async function disconnect(): Promise<void> {
    menu = false;
    await app.disconnect();
  }

  async function present(): Promise<void> {
    menu = false;
    if (document.fullscreenElement) await document.exitFullscreen().catch(() => {});
    else await document.documentElement.requestFullscreen?.().catch(() => {});
  }

  async function swapSides(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.swap(!swapped)));
  }

  async function saveReference(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.saveBaseline()));
  }

  function leave(path: string): void {
    menu = false;
    onGo(path);
  }

  onMount(() => {
    void homeApi
      .results()
      .then((r) => (results = r.experiments))
      .catch(() => (resultsFailed = true));
    const fs = (): void => {
      presenting = document.fullscreenElement !== null;
    };
    document.addEventListener('fullscreenchange', fs);
    void lookForNode();
    const t = window.setInterval(() => void lookForNode(), 2500);
    const esc = (e: KeyboardEvent): void => {
      if (e.key === 'Escape') menu = false;
    };
    window.addEventListener('keydown', esc);
    return () => {
      window.clearInterval(t);
      window.removeEventListener('keydown', esc);
      document.removeEventListener('fullscreenchange', fs);
    };
  });
</script>

<section class="home care {phase}" class:presenting>
  <header class="top">
    <span class="brand">
      <svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="9" fill="var(--accent)" />
        <path d="M5 17h4l3-7 5 14 3-10 2 3h5" fill="none" stroke="#fff" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" />
      </svg>
      Rezon
    </span>
    {#if sim && phase === 'live'}<span class="badge">SIMULATION</span>{/if}
    <span class="grow"></span>
    {#if phase === 'live'}
      <button class="pill" class:warn={warned > 0} onclick={() => (details = !details)} aria-expanded={details}>
        <span class="dot {warned > 0 ? 'warn' : 'ok'}" aria-hidden="true"></span>
        {warned > 0 ? 'Check the device' : 'Device healthy'}
      </button>
      {#if !presenting}
        <button class="ghost" onclick={() => leave('/record')}>
          {#if app.recActive}<span class="dot err" aria-hidden="true"></span> Recording{:else}Start recording{/if}
        </button>
      {/if}
    {/if}
    <button class="ghost" onclick={present}>{presenting ? 'Exit full screen' : 'Present'}</button>
    {#if !presenting}
      <button class="ghost" onclick={() => (menu = !menu)} aria-expanded={menu} aria-haspopup="true">Lab</button>
    {/if}
    {#if menu}
      <div class="menu">
        {#each groups as grp (grp.name)}
          <div>
            <h3>{grp.name}</h3>
            {#each grp.pages as p (p.path)}<button onclick={() => leave(p.path)}>{p.label}</button>{/each}
          </div>
        {/each}
        <div class="menufoot">
          <button onclick={() => app.setTheme(app.theme === 'dark' ? 'light' : 'dark')}>Lab theme: {app.theme}</button>
          {#if link === 'connected'}
            <button onclick={swapSides} title="The case decides which side is which: swap when it is turned round">
              Swap left and right{swapped ? ' (on)' : ''}
            </button>
            <button onclick={disconnect}>Disconnect</button>
          {/if}
        </div>
      </div>
    {/if}
  </header>

  {#if phase !== 'live'}
    <div class="stage">
      <div class="pitch">
        <h1>Rezon hears footsteps through the floor.</h1>
        <p>No cameras, no wearables: one small device on the floor tells where a step came from.</p>
      </div>
      <button class="orb" onclick={connect} disabled={phase === 'busy'} aria-label={phase === 'busy' ? 'Connecting' : 'Connect the device'}>
        <span class="coreBig"><Core mood={phase === 'busy' ? 'busy' : 'idle'} /></span>
        <span class="orbText">{phase === 'busy' ? 'Connecting' : 'Connect'}</span>
      </button>
      <p class="hint" role="status">
        {#if app.ws !== 'open'}
          The lab server is not running.
        {:else if message}
          {message}
        {:else if phase === 'busy'}
          Listening to the floor…
        {:else if node}
          <span class="dot ok" aria-hidden="true"></span> Device ready on {node.device}
        {:else}
          Looking for the device…
        {/if}
      </p>
      {#if phase === 'idle' && !node}
        <button class="ghost" onclick={() => go({ kind: 'sim' })}>Start the simulation</button>
      {/if}
    </div>
  {:else}
    <div class="hero" aria-live="polite">
      {#if shown === 'left' || shown === 'right'}
        <h1>Someone walked by on the <span class:l={shown === 'left'} class:r={shown === 'right'}>{shown}</span></h1>
      {:else if shown === 'same'}
        <h1>A step in front, behind or too far to tell</h1>
      {:else}
        <h1>Walk past the device to try it</h1>
      {/if}
      <p>{last ? why : 'Rezon feels each step through the floor and tells which side it came from.'}</p>
      {#if last}<p class="who">{walkerPace(last, app.locate?.pace?.calibrated ?? false)}</p>{/if}
    </div>

    <div class="bento">
      <article class="tile radar" style="--i:0">
        <h2>Where the steps came from{#if swapped}<span class="note">left and right swapped</span>{/if}</h2>
        <div class="fill"><LocateRadar /></div>
      </article>

      <article class="tile kpi" style="--i:1">
        <h2>Steps heard</h2>
        <b class="big"><Counter value={total} /></b>
        <div class="split" role="img" aria-label={`${sides.left} left, ${sides.right} right, ${sides.same} not sure`}>
          {#if total}
            <i style:flex-grow={sides.left} class="l"></i><i style:flex-grow={sides.same} class="n"></i><i style:flex-grow={sides.right} class="r"></i>
          {:else}<i class="empty" style:flex-grow={1}></i>{/if}
        </div>
        <div class="keys">
          <span><i class="l"></i>left <b>{sides.left}</b></span>
          <span><i class="n"></i>not sure <b>{sides.same}</b></span>
          <span><i class="r"></i>right <b>{sides.right}</b></span>
        </div>
      </article>

      <article class="tile kpi" style="--i:2">
        <h2>Side accuracy in tests</h2>
        <b class="big">{#if accuracy !== null}<Counter value={accuracy} /><small>%</small>{:else}–{/if}</b>
        <p class="sub">
          {#if accuracy !== null}
            {sidedRight} of {sided} steps where it named a side{testPeople ? ` · ${testPeople}\xa0${testPeople === 1 ? 'person' : 'people'}` : ''}{inSample ? ' · early\xa0result' : ''}
          {:else}
            No side test logged yet
          {/if}
        </p>
      </article>

      <article class="tile kpi device" style="--i:3">
        <div class="ring">
          <span class="coreSmall"><Core mood="live" health={known ? passed / known : 0} warn={warned > 0} /></span>
        </div>
        <div>
          <h2>Device</h2>
          <b class="state">{warned > 0 ? 'Check it' : known === 0 ? 'Starting' : 'Healthy'}</b>
          <p class="sub">{passed} of {known} checks passed</p>
          <button class="link" onclick={() => (details = !details)}>{details ? 'Hide details' : 'Details'}</button>
        </div>
      </article>

      <article class="tile vib" style="--i:4">
        <h2>Floor vibration, live</h2>
        <div class="fill"><VibrationLine /></div>
      </article>

      <article class="tile results" style="--i:5">
        <h2>Tested on a real floor</h2>
        <div class="fill"><ResultsTile all={results} failed={resultsFailed} /></div>
      </article>
    </div>

    {#if details}
      <div class="details">
        <article class="tile checks">
          <h2>Device checks</h2>
          <ul>
            {#each checks as c (c.id)}
              <li>
                <span class="mark {c.state}" aria-hidden="true">{c.state === 'ok' ? '✓' : c.state === 'warn' ? '!' : '·'}</span>
                <span>{c.label}</span>
                {#if c.id === 'rest' && c.state === 'wait' && app.locate?.health?.rest}
                  <button class="link" onclick={saveReference}>save as reference</button>
                {:else}
                  <span class="muted detail">{c.state === 'wait' ? `not set · ${c.detail}` : c.detail}</span>
                {/if}
              </li>
            {/each}
          </ul>
          <p class="sub">{rate.toLocaleString('en', { maximumFractionDigits: 1 })} samples a second from each sensor</p>
        </article>
        <article class="tile heatmap">
          <h2>Vibration heat map <span class="unit">Hz, last 20 s</span><span class="scale" aria-hidden="true">quiet <i></i> strong</span></h2>
          <div class="fill"><HeatMap /></div>
        </article>
      </div>
    {/if}
  {/if}
</section>

<style>
  .home {
    position: relative;
    display: flex;
    flex-direction: column;
    height: 100%;
    min-height: 0;
    padding: 18px 28px 28px;
    background:
      radial-gradient(90% 60% at 15% 0%, rgba(26, 138, 168, 0.08) 0%, transparent 60%),
      var(--bg);
    overflow: auto;
  }
  .top {
    display: flex;
    align-items: center;
    gap: 10px;
    position: relative;
    z-index: 5;
    min-height: 38px;
  }
  .brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    font-family: var(--display);
    font-weight: 650;
    font-size: 19px;
    letter-spacing: -0.01em;
  }
  .grow {
    flex: 1;
  }
  .badge {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    padding: 3px 10px;
    border-radius: 20px;
    color: var(--warn);
    background: rgba(183, 121, 31, 0.1);
  }
  .ghost,
  .pill {
    border: 1px solid var(--line2);
    border-radius: 20px;
    padding: 6px 15px;
    display: inline-flex;
    gap: 8px;
    align-items: center;
    font-size: 13.5px;
  }
  .ghost {
    background: transparent;
    color: var(--muted);
  }
  .ghost:hover {
    color: var(--text);
  }
  .pill {
    background: var(--panel);
    font-weight: 600;
  }
  .pill.warn {
    color: var(--warn);
  }
  .link {
    background: none;
    border: 0;
    padding: 0;
    color: var(--accent);
    font-size: 13px;
  }
  .menu {
    position: absolute;
    right: 0;
    top: 46px;
    display: grid;
    grid-template-columns: repeat(3, 130px);
    gap: 6px 18px;
    padding: 16px 18px;
    border-radius: 16px;
    background: var(--panel);
    border: 1px solid var(--line);
    box-shadow: 0 18px 50px rgba(16, 40, 48, 0.16);
    animation: rise 0.2s ease-out;
  }
  .menu h3 {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--muted);
    margin-bottom: 6px;
  }
  .menu button {
    display: block;
    width: 100%;
    text-align: left;
    background: none;
    border: 0;
    border-radius: 8px;
    padding: 6px 8px;
  }
  .menu button:hover {
    background: var(--panel2);
  }
  .menufoot {
    grid-column: 1 / -1;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 8px;
    border-top: 1px solid var(--line);
    padding-top: 8px;
  }
  .menufoot button {
    width: auto;
  }

  /* ---------------------------------------------------------------- the connect stage */
  .stage {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 24px;
    min-height: 480px;
    text-align: center;
  }
  .pitch h1 {
    font-family: var(--display);
    font-size: clamp(30px, 3.4vw, 46px);
    font-weight: 650;
    letter-spacing: -0.02em;
    line-height: 1.1;
  }
  .pitch p {
    margin: 12px auto 0;
    max-width: 560px;
    font-size: 17px;
    color: var(--muted);
  }
  .orb {
    position: relative;
    width: min(36vh, 290px);
    aspect-ratio: 1;
    border: 0;
    border-radius: 50%;
    background: none;
    padding: 0;
    transition: transform 0.35s cubic-bezier(0.2, 0.9, 0.3, 1.2);
  }
  .orb:hover:not(:disabled) {
    transform: scale(1.03);
    border: 0;
  }
  .orb:active:not(:disabled) {
    transform: scale(0.97);
  }
  .orb:disabled {
    opacity: 1;
    cursor: progress;
  }
  .coreBig {
    display: block;
    width: 100%;
    height: 100%;
    view-transition-name: rz-core;
  }
  .orbText {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    font-family: var(--display);
    font-size: 22px;
    font-weight: 600;
    color: var(--accent);
  }
  .hint {
    margin: 0;
    color: var(--muted);
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 22px;
  }

  /* ---------------------------------------------------------------- live: headline */
  .hero {
    margin: 18px 0 16px;
    min-height: 74px;
  }
  .hero h1 {
    font-family: var(--display);
    font-size: clamp(26px, 2.6vw, 38px);
    font-weight: 650;
    letter-spacing: -0.02em;
    line-height: 1.15;
  }
  .hero h1 span {
    padding: 0 0.18em;
    border-radius: 0.2em;
    transition: background-color 0.3s;
  }
  .hero h1 span.l {
    background: color-mix(in srgb, var(--side-left) 16%, transparent);
    box-shadow: inset 0 -0.12em 0 var(--side-left);
  }
  .hero h1 span.r {
    background: color-mix(in srgb, var(--side-right) 16%, transparent);
    box-shadow: inset 0 -0.12em 0 var(--side-right);
  }
  .hero p {
    margin: 6px 0 0;
    font-size: 15px;
    color: var(--muted);
  }
  .hero p.who {
    margin-top: 2px;
    color: var(--text, inherit);
    font-weight: 600;
  }

  /* ---------------------------------------------------------------- the grid */
  .bento {
    flex: 1 0 auto;
    min-height: 600px;
    display: grid;
    gap: 16px;
    grid-template-columns: repeat(12, minmax(0, 1fr));
    grid-template-rows: auto minmax(180px, 1fr) minmax(230px, 1.2fr);
    grid-template-areas:
      'radar radar radar radar radar k1 k1 k2 k2 k3 k3 k3'
      'radar radar radar radar radar vib vib vib vib vib vib vib'
      'radar radar radar radar radar res res res res res res res';
  }
  .tile {
    min-width: 0;
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 18px 20px;
    border-radius: 16px;
    background: var(--panel);
    border: 1px solid var(--line);
    box-shadow: var(--shadow);
    animation: rise 0.5s cubic-bezier(0.2, 0.8, 0.3, 1) both;
    animation-delay: calc(80ms + var(--i, 0) * 60ms);
  }
  .radar {
    grid-area: radar;
  }
  .kpi:nth-of-type(2) {
    grid-area: k1;
  }
  .kpi:nth-of-type(3) {
    grid-area: k2;
  }
  .kpi:nth-of-type(4) {
    grid-area: k3;
  }
  .vib {
    grid-area: vib;
  }
  .results {
    grid-area: res;
  }
  .tile h2 {
    font-size: 14px;
    font-weight: 600;
    text-transform: none;
    letter-spacing: 0;
    color: var(--text);
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .note {
    margin-left: auto;
    font-size: 12px;
    font-weight: 400;
    color: var(--muted);
  }
  .fill {
    flex: 1;
    min-height: 0;
    position: relative;
  }
  .big {
    font-family: var(--display);
    font-size: 40px;
    font-weight: 650;
    line-height: 1;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
  }
  .big small {
    font-size: 22px;
    font-weight: 600;
    margin-left: 2px;
    color: var(--muted);
  }
  .sub {
    margin: 0;
    font-size: 12.5px;
    color: var(--muted);
    line-height: 1.35;
  }
  .device {
    flex-direction: row;
    align-items: center;
    gap: 16px;
  }
  .device > div:last-child {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: flex-start;
  }
  .state {
    font-family: var(--display);
    font-size: 24px;
    font-weight: 650;
  }
  .ring {
    flex: none;
    width: 84px;
    aspect-ratio: 1;
  }
  .coreSmall {
    display: block;
    width: 100%;
    height: 100%;
    view-transition-name: rz-core;
  }
  .split {
    flex: none;
    display: flex;
    gap: 2px;
    height: 8px;
  }
  .split i {
    flex-basis: 0;
    transition: flex-grow 0.6s cubic-bezier(0.2, 0.8, 0.3, 1);
  }
  .split i:first-child {
    border-radius: 4px 0 0 4px;
  }
  .split i:last-child {
    border-radius: 0 4px 4px 0;
  }
  i.l {
    background: var(--side-left);
  }
  i.r {
    background: var(--side-right);
  }
  i.n {
    background: var(--side-none);
  }
  i.empty {
    background: var(--panel2);
    border-radius: 4px !important;
  }
  .keys {
    display: flex;
    flex-wrap: wrap;
    gap: 2px 12px;
    font-size: 12px;
    color: var(--muted);
  }
  .keys span {
    display: inline-flex;
    gap: 5px;
    align-items: center;
  }
  .keys i {
    width: 9px;
    height: 9px;
    border-radius: 3px;
  }
  .keys b {
    color: var(--text);
    font-weight: 600;
  }

  /* ---------------------------------------------------------------- details */
  .details {
    margin-top: 16px;
    display: grid;
    gap: 16px;
    grid-template-columns: minmax(280px, 4fr) 8fr;
    min-height: 260px;
  }
  .checks ul {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 7px;
    font-size: 13.5px;
  }
  .checks li {
    display: grid;
    grid-template-columns: 20px auto 1fr;
    gap: 8px;
    align-items: center;
    white-space: nowrap;
  }
  .detail {
    text-align: right;
    font-size: 12.5px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .checks .link {
    justify-self: end;
  }
  .mark {
    width: 18px;
    height: 18px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    font-size: 11px;
    font-weight: 700;
    color: #fff;
    background: var(--line2);
  }
  .mark.ok {
    background: var(--ok);
  }
  .mark.warn {
    background: var(--warn);
  }
  .unit {
    font-weight: 400;
    font-size: 12px;
    color: var(--muted);
  }
  .scale {
    margin-left: auto;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-weight: 400;
    font-size: 12px;
    color: var(--muted);
  }
  .scale i {
    width: 70px;
    height: 7px;
    border-radius: 4px;
    background: linear-gradient(90deg, var(--heat-0), var(--heat-1), var(--heat-2));
    border: 1px solid var(--line);
  }

  /* ---------------------------------------------------------------- present (full screen) */
  .presenting {
    padding: 22px 36px 32px;
  }

  @keyframes rise {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
    to {
      opacity: 1;
      transform: none;
    }
  }
  @media (max-height: 820px) and (min-width: 1151px) {
    .home {
      padding: 12px 22px 18px;
    }
    .hero {
      margin: 10px 0 12px;
      min-height: 0;
    }
    .hero h1 {
      font-size: 28px;
    }
    .hero p {
      margin-top: 3px;
      font-size: 14px;
    }
    .bento {
      gap: 12px;
      min-height: 560px;
      grid-template-rows: auto minmax(150px, 0.8fr) minmax(220px, 1.2fr);
    }
    .tile {
      padding: 14px 16px;
      gap: 8px;
    }
    .big {
      font-size: 34px;
    }
    .ring {
      width: 70px;
    }
  }
  @media (max-width: 1150px) {
    .bento {
      grid-template-columns: repeat(3, minmax(0, 1fr));
      grid-template-rows: none;
      grid-auto-rows: minmax(150px, auto);
      grid-template-areas:
        'radar radar radar'
        'k1 k2 k3'
        'vib vib vib'
        'res res res';
    }
    .radar {
      min-height: 440px;
    }
    .details {
      grid-template-columns: 1fr;
    }
  }
  @media (max-width: 620px) {
    .bento {
      grid-template-columns: minmax(0, 1fr);
      grid-template-areas: 'radar' 'k1' 'k2' 'k3' 'vib' 'res';
    }
    .menu {
      grid-template-columns: 1fr;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .tile,
    .menu {
      animation: none;
    }
  }
</style>
