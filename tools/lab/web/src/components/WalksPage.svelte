<script lang="ts">
  // Walks (WEB_API.md section 17): choose floor, footwear and pace, press Record; the server counts the passes and
  // stops the recording after the tenth.
  import { onMount } from 'svelte';
  import DataRootCard from './DataRootCard.svelte';
  import { api, ApiError } from '../lib/api';
  import { app } from '../lib/store.svelte';
  import type { RecordOptions } from '../lib/types';
  import { FLOORS, FOOTWEAR, GAIN, PACES, SITE, TARGET, sensorsFor, walksApi } from '../lib/walks';
  import type { RecordedWalk, WalkPace } from '../lib/walks';

  const KEY = 'rzlab.walks';
  const NO_STEPS_S = 25;

  let floorIx = $state(0);
  let shoeIx = $state(0);
  let pace = $state<WalkPace>('slow');
  let person = $state('');
  let opts = $state.raw<RecordOptions | null>(null);
  let recorded = $state.raw<RecordedWalk[]>([]);
  let err = $state('');
  let busy = $state(false);
  let quietFor = $state(0);

  const w = $derived(app.walks);
  const active = $derived(w?.state === 'countdown' || w?.state === 'recording' || w?.state === 'finishing');
  const floor = $derived(FLOORS[floorIx]);
  const shoe = $derived(FOOTWEAR[shoeIx]);
  const gains = $derived(app.config?.streams.find((s) => s.name === 'adc_raw')?.channels.map((c) => c.gain) ?? []);
  const gainOk = $derived(gains.length > 0 && gains.every((g) => g === GAIN));
  const simulated = $derived(opts?.node?.simulated ?? false);
  const blockers = $derived((opts?.blockers ?? []).filter((b) => b.code !== 'recording_active'));
  const last = $derived(app.recording?.last ?? null);
  const showLast = $derived(!active && last !== null && w?.session === last.session);
  const doneCells = $derived(
    FLOORS.reduce((n, _f, f) => n + FOOTWEAR.reduce((m, _s, s) => m + PACES.filter((p) => best(f, s, p) >= TARGET).length, 0), 0),
  );

  /** Most passes in one recording of this combination (recordings of the simulator count only with the simulator). */
  function best(f: number, s: number, p: WalkPace): number {
    return Math.max(
      0,
      ...recorded
        .filter(
          (r) =>
            r.floor === FLOORS[f].floor &&
            r.surface === FLOORS[f].surface &&
            r.footwear === FOOTWEAR[s].name &&
            r.pace === p &&
            r.simulated === simulated,
        )
        .map((r) => r.passes),
    );
  }

  async function load(): Promise<void> {
    try {
      const [o, r] = await Promise.all([api.recOptions(), walksApi.recorded()]);
      opts = o;
      recorded = r.recorded;
    } catch (e) {
      err = e instanceof ApiError ? e.message : String(e);
    }
  }

  function remember(): void {
    try {
      localStorage.setItem(KEY, JSON.stringify({ floorIx, shoeIx, pace, person }));
    } catch {
      /* a convenience only */
    }
  }

  onMount(() => {
    try {
      const v = JSON.parse(localStorage.getItem(KEY) ?? '{}');
      if (FLOORS[v.floorIx]) floorIx = v.floorIx;
      if (FOOTWEAR[v.shoeIx]) shoeIx = v.shoeIx;
      if (PACES.includes(v.pace)) pace = v.pace;
      if (v.person === 'P1' || v.person === 'P2') person = v.person;
    } catch {
      /* nothing remembered */
    }
  });

  // The node or its state changed, or a recording ended: what blocks Record and what is recorded may differ.
  $effect(() => {
    void app.connection?.state;
    void app.recording?.state;
    void load();
  });

  // Keep the node measuring while the page is open, so the floor's noise is known before Record. One try per idle
  // period: a node that refuses is not asked again every second.
  let tried = false;
  $effect(() => {
    if (app.status?.acquiring) tried = false;
    else if (!tried && !busy && app.connection?.state === 'connected' && app.status && app.recording?.state === 'idle') {
      tried = true;
      void app.startAcq();
    }
  });

  /** After a full recording: the next pace in the same footwear, then the next footwear on the same floor. */
  function advance(): void {
    for (let s = 0; s < FOOTWEAR.length; s++) {
      const six = (shoeIx + s) % FOOTWEAR.length;
      const p = PACES.find((x) => best(floorIx, six, x) < TARGET);
      if (p) {
        shoeIx = six;
        pace = p;
        remember();
        return;
      }
    }
  }

  // ------------------------------------------------------------------------------------------- sound
  let audio: AudioContext | null = null;
  function beep(hz: number, ms: number, delay_ms = 0): void {
    if (!audio) return;
    const t = audio.currentTime + delay_ms / 1000;
    const o = audio.createOscillator();
    const g = audio.createGain();
    o.frequency.value = hz;
    g.gain.setValueAtTime(0.4, t);
    g.gain.setValueAtTime(0.4, t + ms / 1000 - 0.02);
    g.gain.linearRampToValueAtTime(0, t + ms / 1000);
    o.connect(g).connect(audio.destination);
    o.start(t);
    o.stop(t + ms / 1000);
  }

  let was = { state: '', done: 0, sec: 0 };
  let quietSince = 0;
  $effect(() => {
    if (!w) return;
    const sec = w.state === 'countdown' && w.go_in_s !== null ? Math.ceil(w.go_in_s) : 0;
    if (sec > 0 && sec !== was.sec) beep(660, 120);
    if (was.state === 'countdown' && w.state === 'recording') beep(1320, 500);
    if (w.done > was.done && w.done < w.target) beep(990, 180);
    if (was.state === 'finishing' && w.state === 'done' && w.done >= w.target) {
      for (const k of [0, 1, 2]) beep(1320, 160, k * 240);
      void load().then(advance);
    }
    if (w.state !== 'recording' || w.in_pass || w.done !== was.done || quietSince === 0) quietSince = performance.now();
    quietFor = (performance.now() - quietSince) / 1000;
    was = { state: w.state, done: w.done, sec };
  });

  // ---------------------------------------------------------------------------------------- commands
  async function run(f: () => Promise<unknown>): Promise<void> {
    busy = true;
    err = '';
    try {
      await f();
    } catch (e) {
      err = e instanceof ApiError ? e.message : String(e);
    } finally {
      busy = false;
    }
  }

  function record(): Promise<void> {
    audio ??= new AudioContext();
    void audio.resume();
    remember();
    return run(() =>
      walksApi.start({
        site: SITE,
        room: floor.room,
        floor: floor.floor,
        surface: floor.surface,
        footwear: shoe.name,
        shoes: shoe.shoes,
        pace,
        persons: [person],
        sensors: sensorsFor(gains.length),
      }),
    );
  }

  function stop(): Promise<void> {
    app.stopRequested = true;
    return run(() => walksApi.stop());
  }

  /** The node takes a new gain only while it is not measuring. */
  function setGain(): Promise<void> {
    return run(async () => {
      await api.acquisition('stop');
      for (let ch = 0; ch < gains.length; ch++) await api.set(`adc.gain.${ch}`, GAIN);
      await api.acquisition('start');
    });
  }
</script>

<div class="stack">
  {#if opts && !opts.data_root.ok}
    <DataRootCard root={opts.data_root} onchanged={load} />
  {/if}

  {#if active && w}
    <section class="card live">
      <div class="what">{w.form?.floor} · {w.form?.surface} · {w.form?.footwear} · <strong>{w.form?.pace}</strong></div>
      {#if w.state === 'countdown'}
        <div class="huge">{w.go_in_s === null ? '…' : Math.max(1, Math.ceil(w.go_in_s))}</div>
        <div class="hint">Get to the start of the line and stand still.</div>
      {:else if w.state === 'finishing'}
        <div class="huge">{w.done}<small> / {w.target}</small></div>
        <div class="hint">Saving…</div>
      {:else}
        <div class="huge" aria-live="polite">{w.done}<small> / {w.target}</small></div>
        <div class="hint">
          {#if w.in_pass}Walking… stop past the end mark and stand still until the beep.
          {:else}<strong>Walk now.</strong> Pass {w.done + 1} of {w.target}.{/if}
        </div>
        {#if quietFor > NO_STEPS_S}
          <div class="banner">No steps found for {Math.floor(quietFor)} s. If you walked, the steps are too weak to count here: stop and tell Claude.</div>
        {/if}
      {/if}
      {#if w.clipped > 0}
        <div class="banner">{w.clipped} samples at full scale: the gain is too high for these steps.</div>
      {/if}
      <div class="row center">
        <button class="danger bigbtn" disabled={busy || w.state === 'finishing'} onclick={stop}>Stop</button>
        <button class="bigbtn" disabled={busy || w.state !== 'recording' || w.done === 0} onclick={() => run(walksApi.undo)}>Remove last pass</button>
      </div>
      <div class="muted mono">level {w.level_mv ?? '–'} mV · counts above {w.threshold_mv ?? '–'} mV · short noises ignored {w.ignored}</div>
    </section>
  {:else}
    <section class="card">
      <div class="pick" role="group" aria-label="Floor">
        {#each FLOORS as f, i (f.room)}<button class:on={i === floorIx} aria-pressed={i === floorIx} onclick={() => (floorIx = i)}>{f.label}</button>{/each}
      </div>
      <div class="pick" role="group" aria-label="Footwear">
        {#each FOOTWEAR as s, i (s.name)}<button class:on={i === shoeIx} aria-pressed={i === shoeIx} onclick={() => (shoeIx = i)}>{s.name}</button>{/each}
      </div>
      <div class="pick" role="group" aria-label="Pace">
        {#each PACES as p (p)}<button class:on={p === pace} aria-pressed={p === pace} onclick={() => (pace = p)}>{p}</button>{/each}
      </div>
      <div class="row small">
        <span class="muted">Walker</span>
        <span class="seg">
          {#each ['P1', 'P2'] as p (p)}<button class:on={p === person} aria-pressed={p === person} onclick={() => ((person = p), remember())}>{p}</button>{/each}
        </span>
        <span class="muted">Gain</span>
        {#if gains.length === 0}<span class="muted">no node</span>
        {:else if gainOk}<span class="chip ok">x{GAIN}</span>
        {:else}
          <span class="chip warn">{gains.map((g) => `x${g}`).join(' / ')}</span>
          <button disabled={busy} onclick={setGain}>Set x{GAIN}</button>
        {/if}
        <span class="muted">{SITE} · {gains.length === 1 ? 'one bare geophone' : 'geophones 123 mm apart'}, line 1 m in front</span>
      </div>
      {#if simulated}<div class="banner">This is the simulator, not the rig.</div>{/if}
      {#each blockers as b (b.code)}<div class="inline-err">{b.message}</div>{/each}
      {#if !person}<div class="inline-err">Choose your own number (P1 or P2) once; it is remembered.</div>{/if}
      <button class="primary record" disabled={busy || !person || !(opts?.can_start ?? false)} onclick={record}>
        ● Record {floor.label} · {shoe.name} · {pace}
      </button>
      {#if best(floorIx, shoeIx, pace) >= TARGET}<div class="muted">Already recorded; recording it again makes a second file.</div>{/if}
      {#if err}<div class="inline-err">{err}</div>{/if}
    </section>
  {/if}

  {#if showLast && last}
    <section class="card">
      <header>
        <h2>Last recording</h2>
        <span class="chip {last.ok ? 'ok' : 'err'}">{last.ok ? 'saved' : 'problems'}</span>
        <span>{w?.done} / {w?.target} passes</span>
        <span class="mono muted">{last.session}</span>
        {#if w && w.clipped > 0}<span class="chip warn">{w.clipped} clipped samples</span>{/if}
        {#if last.ended_by === 'link_lost'}<span class="chip err">the rig disconnected</span>{/if}
      </header>
      {#each last.problems as p, i (i)}<div class="inline-err">{p}</div>{/each}
      {#if w && w.passes.length > 0}
        <div class="muted mono">walked: {w.passes.map((p) => `${p.walk_s} s`).join(' · ')}</div>
      {/if}
    </section>
  {/if}

  <section class="card">
    <header><h2>Progress</h2><span>{doneCells} / {FLOORS.length * FOOTWEAR.length * PACES.length}</span></header>
    <div class="grid3">
      {#each FLOORS as f, fi (f.room)}
        <table>
          <thead><tr><th>{f.label}</th>{#each PACES as p (p)}<th>{p}</th>{/each}</tr></thead>
          <tbody>
            {#each FOOTWEAR as s, si (s.name)}
              <tr>
                <td>{s.name}</td>
                {#each PACES as p (p)}
                  {@const n = best(fi, si, p)}
                  <td><span class="chip {n >= TARGET ? 'ok' : n > 0 ? 'warn' : ''}">{n >= TARGET ? '✓' : n > 0 ? `${n}/${TARGET}` : '–'}</span></td>
                {/each}
              </tr>
            {/each}
          </tbody>
        </table>
      {/each}
    </div>
  </section>
</div>

<style>
  .pick {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
  }
  .pick button {
    flex: 1 1 130px;
    padding: 14px 10px;
    font-size: 17px;
  }
  .pick button.on {
    background: var(--accent);
    border-color: var(--accent);
    color: #04202b;
    font-weight: 600;
  }
  .small {
    align-items: center;
    margin-bottom: 12px;
  }
  .record {
    width: 100%;
    padding: 22px;
    font-size: 22px;
    margin-top: 6px;
  }
  .live {
    text-align: center;
    padding: 24px;
  }
  .what {
    font-size: 20px;
  }
  .huge {
    font-size: min(38vh, 30vw);
    line-height: 1.1;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }
  .huge small {
    font-size: 40%;
    color: var(--muted);
  }
  .hint {
    font-size: 24px;
    margin-bottom: 16px;
  }
  .center {
    justify-content: center;
    margin: 14px 0;
  }
  .bigbtn {
    padding: 14px 26px;
    font-size: 18px;
  }
</style>
