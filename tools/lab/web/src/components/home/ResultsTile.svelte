<script lang="ts">
  // Logged results only (GET /api/home/results reads the experiment notes; HomePage fetches them): every step of the
  // newest side test as bars, and the headline of the other finished experiments. In-sample results say so.
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { reducedMotion, sideTest, walkName, type ExperimentResult } from '../../lib/home';

  interface Props {
    all: ExperimentResult[] | null;
    failed: boolean;
  }
  let { all, failed }: Props = $props();
  let table = $state(false);
  const grow = new Tween(0, { duration: reducedMotion() ? 0 : 1200, easing: cubicOut });

  const test = $derived(sideTest(all));
  const others = $derived(all ? [...all].reverse().filter((e) => e.status === 'done' && e.score.length > 0 && e.pack !== test?.pack) : []);
  $effect(() => {
    if (test) void grow.set(1);
  });

  const pct = (v: number, n: number): string => `${n > 0 ? (100 * v * grow.current) / n : 0}%`;
  const total = (e: ExperimentResult): [number, number] => [e.score.reduce((s, r) => s + r.right, 0), e.score.reduce((s, r) => s + r.right + r.same + r.wrong, 0)];
</script>

{#if failed}
  <p class="muted small">The results could not be read.</p>
{:else if all === null}
  <div class="skel" style="height:100%" aria-hidden="true"></div>
{:else if !test}
  <p class="muted small">No side test is logged yet.</p>
{:else}
  <div class="res">
    <div class="head">
      <span class="cap">{test.score.length} test walks · {test.date}{test.people ? ` · ${test.people} ${test.people === 1 ? 'person' : 'people'}` : ''}</span>
      <button class="link" onclick={() => (table = !table)} aria-pressed={table}>{table ? 'Chart' : 'Table'}</button>
    </div>
    {#if table}
      <table>
        <thead><tr><th>Walk</th><th>Correct</th><th>Not sure</th><th>Wrong</th></tr></thead>
        <tbody>
          {#each test.score as r, i (r.set)}
            <tr><td>{walkName(r.set, i)}</td><td>{r.right}</td><td>{r.same}</td><td>{r.wrong}</td></tr>
          {/each}
        </tbody>
      </table>
    {:else}
      <div class="bars">
        {#each test.score as r, i (r.set)}
          {@const n = r.right + r.same + r.wrong}
          <div class="row" title={`${r.set}: ${r.right} correct, ${r.same} not sure, ${r.wrong} wrong`}>
            <span class="name">{walkName(r.set, i)}</span>
            <span class="track">
              {#if r.right}<i class="right" style:width={pct(r.right, n)}></i>{/if}
              {#if r.same}<i class="same" style:width={pct(r.same, n)}></i>{/if}
              {#if r.wrong}<i class="wrong" style:width={pct(r.wrong, n)}></i>{/if}
            </span>
            <span class="num">{r.right}/{n}</span>
          </div>
        {/each}
      </div>
    {/if}
    <div class="foot">
      <span class="key"><i class="right"></i>correct side</span>
      <span class="key"><i class="same"></i>not sure (front, back or far)</span>
      <span class="key"><i class="wrong"></i>wrong side</span>
      {#if test.in_sample}<span class="note">Early result: limits set on these same walks</span>{/if}
    </div>
    {#if others.length}
      <div class="others">
        {#each others as e (e.id)}
          {@const [ok, n] = total(e)}
          <span><b>{ok} of {n}</b> · {e.title} <span class="muted">{e.date}</span></span>
        {/each}
      </div>
    {/if}
  </div>
{/if}

<style>
  .res {
    display: flex;
    flex-direction: column;
    gap: 10px;
    height: 100%;
    min-height: 0;
  }
  .head {
    display: flex;
    align-items: baseline;
    gap: 12px;
  }
  .cap {
    flex: 1;
    font-size: 13px;
    color: var(--muted);
  }
  .link {
    background: none;
    border: 0;
    color: var(--accent);
    font-size: 12.5px;
    padding: 2px 4px;
  }
  .bars {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .row {
    display: grid;
    grid-template-columns: 96px minmax(0, 1fr) 44px;
    gap: 12px;
    align-items: center;
    font-size: 13px;
  }
  .name {
    color: var(--muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .track {
    display: flex;
    gap: 2px;
    height: 10px;
    background: var(--panel2);
    border-radius: 5px;
  }
  .track i {
    display: block;
    height: 100%;
    min-width: 2px;
  }
  .track i:first-child {
    border-radius: 5px 0 0 5px;
  }
  .track i:last-child {
    border-radius: 0 5px 5px 0;
  }
  .track i:only-child {
    border-radius: 5px;
  }
  i.right {
    background: var(--good);
  }
  i.same {
    background: var(--side-none);
  }
  i.wrong {
    background: var(--bad);
  }
  @media (max-height: 820px) {
    .bars {
      gap: 5px;
    }
    .res {
      gap: 7px;
    }
  }
  .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .foot {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 14px;
    font-size: 12px;
    color: var(--muted);
    align-items: center;
  }
  .key {
    display: inline-flex;
    gap: 6px;
    align-items: center;
  }
  .key i {
    width: 10px;
    height: 10px;
    border-radius: 3px;
  }
  .note {
    margin-left: auto;
    font-style: italic;
  }
  .others {
    margin-top: auto;
    border-top: 1px solid var(--line);
    padding-top: 10px;
    font-size: 13px;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 18px;
  }
  table {
    border-collapse: collapse;
    font-size: 13px;
    width: 100%;
  }
  th,
  td {
    text-align: right;
    padding: 3px 6px;
    font-variant-numeric: tabular-nums;
    border-bottom: 1px solid var(--line);
  }
  th {
    color: var(--muted);
    font-weight: 500;
  }
  th:first-child,
  td:first-child {
    text-align: left;
  }
  .small {
    font-size: 13px;
  }
</style>
