<script lang="ts">
  // Locate: which side did a step come from? First, else much louder, else front/back/far. WEB_API.md section 15.
  import { app } from '../lib/store.svelte';
  import { locateApi, PACE_WORD, personWord, REASON_TEXT, SIDE_WORD, STRANGER, walkerPace } from '../lib/locate';
  import type { CheckOutcome, Pace } from '../lib/locate';
  import LocateRadar from './LocateRadar.svelte';

  let ripples = $state(true);


  const st = $derived(app.locate);
  const steps = $derived(app.locateSteps);
  const last = $derived(steps.length ? steps[steps.length - 1] : null);
  const connected = $derived(app.connection?.state === 'connected');
  const h = $derived(st?.health ?? null);

  const person = $derived(st?.person ?? null);
  const names = $derived(person?.names ?? {});
  const who = $derived(app.locateWalker ?? person?.current ?? null);
  const classes = $derived(person?.model.classes ?? []);
  const truth = $derived(person?.check.truth ?? { person: null, pace: null });
  const tally = $derived(person?.check.tally ?? null);
  const answered = $derived(tally ? tally.right + tally.unknown + tally.wrong : 0);
  const checkedWalks = $derived([...(person?.check.walks ?? [])].reverse().slice(0, 12));
  const OUTCOME_MARK: Record<CheckOutcome, string> = { right: '✓', unknown: '?', wrong: '✗', too_short: '·' };

  function pct(n: number, d: number): string {
    return d ? `${Math.round((100 * n) / d)} %` : '–';
  }
  async function setTruth(p: string | null, pace: Pace | null): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.setTruth(p, pace)));
  }
  async function resetCheck(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.resetCheck()));
  }

  // Enrol here: walks done on the spot become the person model (Refit).
  const enrol = $derived(person?.enrol ?? null);
  const enrolPeople = $derived.by(() => {
    const all = new Set<string>(['P1', 'P2', ...classes, ...Object.keys(names), ...Object.keys(enrol?.counts ?? {})]);
    if (extraPerson) all.add(extraPerson);
    return [...all].filter((x) => /^P\d+$/.test(x)).sort((a, b) => Number(a.slice(1)) - Number(b.slice(1)));
  });
  let extraPerson = $state<string | null>(null);
  let withDay1 = $state(false);
  let clearArmed = $state(false);
  const refit = $derived(enrol?.refit ?? null);
  const refitting = $derived(app.busy === 'refit');
  const enoughToRefit = $derived.by(() => {
    const c = Object.values(enrol?.counts ?? {});
    const min = enrol?.min_walks ?? 3;
    return c.length > 0 && c.every((x) => x.walks >= min) && (c.length >= 2 || withDay1);
  });

  function addPerson(): void {
    extraPerson = `P${enrolPeople.length ? Math.max(...enrolPeople.map((x) => Number(x.slice(1)))) + 1 : 1}`;
  }
  async function setEnrol(p: string | null, pace: Pace | null): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.setEnrol(p, pace)));
  }
  async function undoEnrolWalk(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.undoEnrolWalk()));
  }
  async function clearEnrol(): Promise<void> {
    if (!clearArmed) {
      clearArmed = true;
      setTimeout(() => (clearArmed = false), 4000);
      return;
    }
    clearArmed = false;
    await app.run('locate', async () => (app.locate = await locateApi.clearEnrol()));
  }
  async function doRefit(): Promise<void> {
    await app.run('refit', async () => (app.locate = await locateApi.refit(withDay1)));
  }
  async function undoRefit(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.undoRefit()));
  }

  async function swapSides(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.swap(!(st?.swap_sides ?? false))));
  }
  async function saveBaseline(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.saveBaseline()));
  }
  async function clearTrail(): Promise<void> {
    await app.run('locate', async () => (app.locate = await locateApi.clear()));
    app.locateSteps = [];
  }
</script>

<section class="locate">
  <div class="stage">
    <LocateRadar {ripples} />
    {#if !connected}
      <div class="overlay">
        <p>No node connected.</p>
        <p class="muted">Connect on the Home or Device page: the S3 rig on its USB port, or the Simulator.</p>
      </div>
    {/if}
  </div>

  <aside class="side">
    <div class="card who">
      <header><h2>Who is walking</h2></header>
      {#if !person?.model.loaded}
        <p class="small muted">
          No person model yet. Walk a few passes each under <b>Enrol here</b> below and press <b>Refit</b>, or enrol from
          recordings: <code>python -m rezonating_ml.footprint enrol --data-root &lt;Recordings&gt; --out-dir %APPDATA%\rzlab</code>
        </p>
        {#if person?.model.error}<p class="small note">{person.model.error}</p>{/if}
      {:else if who && who.walker}
        <div class="whoword" class:unk={who.walker === 'unknown'}>{personWord(who.walker, names)}</div>
        <p class="small center">
          confidence {who.confidence != null ? who.confidence.toFixed(2) : '–'} (unknown below {person.model.unknown_threshold?.toFixed(2)})
          · {who.pace ? PACE_WORD[who.pace] : 'pace after 3 steps'}{who.cadence_spm ? ` (${Math.round(who.cadence_spm)} steps/min)` : ''}
        </p>
        {#if classes.length === 2}
          {@const p0 = who.p[classes[0]] ?? 0.5}
          <div class="pbar" title="mean step probability over the walk">
            <span style="width: {100 * p0}%">{personWord(classes[0], names)} {Math.round(100 * p0)} %</span>
            <span style="width: {100 * (1 - p0)}%">{Math.round(100 * (1 - p0))} % {personWord(classes[1], names)}</span>
          </div>
        {/if}
        <p class="small muted">{who.scored_steps} of {who.steps} steps fingerprinted in this walk</p>
        <p class="small muted">
          Model: {person.model.source === 'here' ? 'enrolled here' : person.model.source === 'here+day1' ? 'enrolled here + day 1' : 'day-1 recordings'}{person.model.fitted ? `, ${person.model.fitted.replace('T', ' ')}` : ''}
        </p>
      {:else}
        <p class="small muted">Waiting for a walk… (the answer comes 0.65 s after each step)</p>
      {/if}
    </div>


    <div class="card">
      <header><h2>Enrol here</h2></header>
      <p class="small muted">
        Teach it on this spot: press who walks, then walk past the way you normally would. Each walk is kept 2 s after
        its last step. Aim for 15 walks each, a mix of slow, normal and fast; then press <b>Refit</b>.
      </p>
      <div class="row">
        {#each enrolPeople as c (c)}
          <button class:on={enrol?.person === c} onclick={() => setEnrol(c, enrol?.pace ?? null)}>{personWord(c, names)}</button>
        {/each}
        <button title="enrol one more person" onclick={addPerson}>+</button>
        <button class:on={!enrol?.person} onclick={() => setEnrol(null, null)}>Off</button>
      </div>
      <div class="row">
        {#each ['slow', 'normal', 'fast'] as const as q (q)}
          <button class:on={enrol?.pace === q} disabled={!enrol?.person} onclick={() => setEnrol(enrol?.person ?? null, enrol?.pace === q ? null : q)}>{q}</button>
        {/each}
      </div>
      {#if enrol?.person}
        <p class="small rec">● Enrolling {personWord(enrol.person, names)}{enrol.pace ? `, ${enrol.pace}` : ''}: walk now</p>
      {/if}
      {#if enrol?.last}
        <p class="small">
          Last walk: {personWord(enrol.last.person, names)} · {enrol.last.fingerprinted} of {enrol.last.steps} steps
          {enrol.last.kept ? 'kept' : 'too short, not kept'}{enrol.last.cadence_spm ? ` · ${Math.round(enrol.last.cadence_spm)} steps/min` : ''}
        </p>
      {/if}
      {#each Object.entries(enrol?.counts ?? {}) as [p, c] (p)}
        <p class="small">
          <b>{personWord(p, names)}</b>: {c.walks} walks ({c.steps} steps) · slow {c.slow}, normal {c.normal}, fast {c.fast}
        </p>
      {/each}
      <div class="row">
        <button disabled={!enrol?.last?.kept} onclick={undoEnrolWalk} title="drop the newest enrolled walk">Drop last walk</button>
        <button disabled={!Object.keys(enrol?.counts ?? {}).length} onclick={clearEnrol}>{clearArmed ? 'Sure? Click again' : 'Start over'}</button>
      </div>
      <label class="small"><input type="checkbox" bind:checked={withDay1} /> include the day-1 recordings (data root)</label>
      <div class="row">
        <button class="primary" disabled={!enoughToRefit || refitting} onclick={doRefit}>
          {refitting ? 'Refitting…' : 'Refit'}
        </button>
        <button disabled={!enrol?.can_undo_refit || refitting} onclick={undoRefit}>Undo refit</button>
      </div>
      {#if !enoughToRefit}
        <p class="small muted">Refit needs {enrol?.min_walks ?? 3} walks of each person{withDay1 ? '' : ', two people at least'}.</p>
      {/if}
      {#if refit?.state === 'done' && refit.heldout_here}
        {@const hh = refit.heldout_here}
        <p class="small">
          Refit {refit.t?.slice(11)} ({refit.source === 'here' ? 'walks here only' : 'here + day 1'}, {refit.steps} steps). Each walk
          here left out once and then named: <b>{hh.right} right</b>, {hh.unknown} unknown, {hh.wrong} wrong of {hh.walks}
          (right among answered {pct(hh.right, hh.right + hh.wrong)}) · unknown below {refit.unknown_threshold?.toFixed(2)} · pace {refit.pace}
        </p>
        <p class="small muted">That is a forecast. Test it for real with <b>Check the claim</b> on new walks.</p>
      {:else if refit?.state === 'error'}
        <p class="small note">Refit failed: {refit.error}</p>
      {:else if refit?.state === 'restored'}
        <p class="small muted">Previous model restored ({refit.files?.join(', ')}).</p>
      {/if}
    </div>

    {#if person?.model.loaded}
      <div class="card">
        <header><h2>Check the claim</h2></header>
        <p class="small muted">Say who walks next, then walk past. Each walk is scored 2 s after its last step.</p>
        <div class="row">
          {#each classes as c (c)}
            <button class:on={truth.person === c} onclick={() => setTruth(c, truth.pace)}>{personWord(c, names)}</button>
          {/each}
          <button class:on={truth.person === STRANGER} onclick={() => setTruth(STRANGER, truth.pace)}>Stranger</button>
          <button class:on={truth.person === null} onclick={() => setTruth(null, null)}>Off</button>
        </div>
        <div class="row">
          {#each ['slow', 'normal', 'fast'] as const as q (q)}
            <button class:on={truth.pace === q} disabled={truth.person === null} onclick={() => setTruth(truth.person, truth.pace === q ? null : q)}>{q}</button>
          {/each}
        </div>
        {#if tally}
          <div class="counts">
            <div><b>{tally.right}</b><span><i class="ok"></i>right {pct(tally.right, answered)}</span></div>
            <div><b>{tally.unknown}</b><span><i class="n"></i>unknown {pct(tally.unknown, answered)}</span></div>
            <div><b>{tally.wrong}</b><span><i class="bad"></i>wrong {pct(tally.wrong, answered)}</span></div>
          </div>
          <p class="small">
            Right among answered: <b>{pct(tally.right, tally.right + tally.wrong)}</b> · pace right {pct(tally.pace_right, tally.pace_n)} of {tally.pace_n}
            · too short {tally.too_short}
          </p>
          {#each Object.entries(tally.by_person) as [p, t] (p)}
            <p class="small">{personWord(p, names)}: {t.right} right, {t.unknown} unknown, {t.wrong} wrong</p>
          {/each}
          <ul class="walks">
            {#each checkedWalks as w (w.t + w.walk)}
              <li class={w.outcome}>
                <b>{OUTCOME_MARK[w.outcome]}</b> {w.t.slice(11)} · {personWord(w.truth.person, names)} → {personWord(w.walker, names)}
                {w.confidence != null ? `(${w.confidence.toFixed(2)})` : ''} · {w.pace ?? '–'}{w.pace_right === false ? ' ✗' : ''} · {w.scored_steps} steps
              </li>
            {/each}
          </ul>
          <div class="row"><button onclick={resetCheck}>Reset score</button></div>
          <p class="small muted">Every scored walk is also written to footprint_check.jsonl next to the model.</p>
        {/if}
      </div>
    {/if}

    <div class="card">
      <div class="sideword" class:l={last?.side === 'left'} class:r={last?.side === 'right'}>{last ? SIDE_WORD[last.side] : '–'}</div>
      {#if last}
        <dl>
          <dt>Why</dt>
          <dd>{REASON_TEXT[last.reason]}</dd>
          <dt>This walk</dt>
          <dd>{last.walk_steps >= 2 ? SIDE_WORD[last.walk_side] : 'needs 2 steps'}</dd>
          <dt>Who and pace</dt>
          <dd>{walkerPace(last, st?.pace?.calibrated ?? false)}</dd>
          <dt>Strength</dt>
          <dd>ch0 {Math.round(last.amp[0])}, ch1 {Math.round(last.amp[1])} (ratio {last.ratio.toFixed(2)})</dd>
          <dt>Who felt it first</dt>
          <dd>{last.reason === 'first' ? `${SIDE_WORD[last.side].toLowerCase()} heard it ${Math.round(last.lead_s * 1e6)} µs first` : `${Math.round(last.tau_s * 1e6)} µs (not clear)`}</dd>
        </dl>
      {:else}
        <p class="muted">Waiting for a step…</p>
      {/if}
    </div>

    <div class="card">
      <header><h2>Rig health</h2></header>
      <p class="small">
        Geophones alike {h?.agree != null ? `${Math.round(100 * h.agree)} % of ${h.agree_n}` : '–'} · quiet level
        {h?.quiet != null ? Math.round(h.quiet) : '–'} · rest {h?.rest ? h.rest.map((v) => Math.round(v)).join(' / ') : '–'}
      </p>
      {#each h?.warnings ?? [] as w (w)}<p class="small note">{w}</p>{/each}
      <div class="row"><button onclick={saveBaseline} disabled={!connected}>Save as the good state</button></div>
      <p class="small muted">
        {h?.baseline ? `Saved ${h.baseline.saved ?? ''}: rest ${h.baseline.rest.map((v) => Math.round(v)).join(' / ')}, quiet ${Math.round(h.baseline.quiet)}.` : 'No good state saved yet: the rest level is not checked.'}
      </p>
    </div>

    <div class="card">
      <header><h2>Settings</h2></header>
      <div class="row">
        <button onclick={swapSides}>Swap left and right{st?.swap_sides ? ' (on)' : ''}</button>
        <label><input type="checkbox" bind:checked={ripples} /> ripples</label>
        <button onclick={clearTrail}>Clear</button>
      </div>
      <p class="small muted">
        Heard first on one side: that side. No clear timing, but 1.5 times louder on one side: that side. Else front, back
        or too far (two geophones on one line can't tell which). The case decides which side is which: swap when it is
        turned round. On the radar, solid dots were clearly first, hollow ones were not.
      </p>
    </div>

    <div class="card">
      <header><h2>Steps heard</h2></header>
      <div class="counts">
        <div><b>{st?.sides?.left ?? 0}</b><span><i class="l"></i>left</span></div>
        <div><b>{st?.sides?.same ?? 0}</b><span><i class="n"></i>not sure</span></div>
        <div><b>{st?.sides?.right ?? 0}</b><span><i class="r"></i>right</span></div>
      </div>
      <p class="small">Steps {st?.steps ?? 0} · skipped: lost samples {st?.skipped_gaps ?? 0}, clipped {st?.skipped_clipped ?? 0}</p>
    </div>
  </aside>
</section>

<style>
  .locate {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 340px;
    gap: 12px;
    height: 100%;
    min-height: 520px;
  }
  .stage {
    position: relative;
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 8px;
    min-height: 480px;
    padding: 10px;
    overflow: hidden;
  }
  .overlay {
    position: absolute;
    inset: auto 0 16px 0;
    text-align: center;
  }
  .overlay p {
    margin: 2px;
  }
  .side {
    display: flex;
    flex-direction: column;
    gap: 10px;
    overflow: auto;
  }
  .sideword {
    font-size: 36px;
    font-weight: 800;
    text-align: center;
    line-height: 1.1;
    margin: 4px 0 8px;
    border-bottom: 4px solid var(--side-none);
    padding-bottom: 8px;
  }
  .sideword.l {
    border-color: var(--side-left);
  }
  .sideword.r {
    border-color: var(--side-right);
  }
  dl {
    display: grid;
    grid-template-columns: auto 1fr;
    gap: 3px 10px;
    margin: 0;
    font-size: 13px;
  }
  dt {
    color: var(--muted);
  }
  dd {
    margin: 0;
  }
  h2 {
    font-size: 14px;
    margin: 0;
  }
  .small {
    font-size: 12.5px;
    margin: 4px 0;
  }
  .note {
    color: var(--warn);
  }
  .row {
    margin-top: 6px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }
  .counts {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin: 4px 0 6px;
  }
  .counts b {
    display: block;
    font-size: 26px;
    font-weight: 650;
    font-variant-numeric: tabular-nums;
  }
  .counts span {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 12px;
    color: var(--muted);
  }
  .counts i {
    width: 9px;
    height: 9px;
    border-radius: 3px;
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
  i.ok {
    background: var(--ok, #3a9d5d);
  }
  i.bad {
    background: var(--bad, #c8463a);
  }
  .whoword {
    font-size: 30px;
    font-weight: 800;
    text-align: center;
    margin: 6px 0 4px;
  }
  .whoword.unk {
    color: var(--muted);
  }
  .center {
    text-align: center;
  }
  .pbar {
    display: flex;
    height: 22px;
    border-radius: 6px;
    overflow: hidden;
    font-size: 11.5px;
    margin: 6px 0 2px;
  }
  .pbar span {
    display: flex;
    align-items: center;
    padding: 0 6px;
    white-space: nowrap;
    overflow: hidden;
    color: #fff;
  }
  .pbar span:first-child {
    background: var(--side-left);
  }
  .pbar span:last-child {
    background: var(--side-right);
    justify-content: flex-end;
  }
  button.on {
    outline: 2px solid var(--accent, #4a7bd0);
    font-weight: 650;
  }
  .walks {
    list-style: none;
    padding: 0;
    margin: 6px 0;
    font-size: 12px;
    max-height: 190px;
    overflow: auto;
  }
  .walks li.right b {
    color: var(--ok, #3a9d5d);
  }
  .walks li.wrong b {
    color: var(--bad, #c8463a);
  }
  .walks li.unknown b,
  .walks li.too_short b {
    color: var(--muted);
  }
  .rec {
    color: var(--bad, #c8463a);
    font-weight: 650;
  }
  code {
    font-size: 11px;
    word-break: break-all;
  }
  @media (max-width: 900px) {
    .locate {
      grid-template-columns: 1fr;
    }
  }
</style>
