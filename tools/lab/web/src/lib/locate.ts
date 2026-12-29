// Locate (WEB_API.md section 15): types and REST calls. Steps arrive as `locate_step` WebSocket events,
// the state as the cached `locate` event.
import { request } from './api';

/** `same`: the step came from the front, the back, or too far away to tell. */
export type Side = 'left' | 'right' | 'same';

/** Rig health from the signal itself. */
export interface RigHealth {
  rest: [number, number] | null;
  quiet: number | null;
  /** Share of the last steps where the two geophones move alike; null before five steps. */
  agree: number | null;
  agree_n: number;
  baseline: { rest: [number, number]; quiet: number; saved?: string } | null;
  /** The node has one geophone (D-034): Locate finds no steps. */
  one_geophone?: boolean;
  warnings: string[];
}

export interface LocateState {
  type: 'locate';
  swap_sides: boolean;
  steps: number;
  sides: Record<Side, number>;
  health: RigHealth;
  skipped_gaps: number;
  skipped_clipped: number;
  noise_rms: number | null;
  fs_hz: number | null;
  /** The pace limits (pace.json next to locate.json, D-030). */
  pace?: { calibrated: boolean; people: string[]; error: string | null };
  /** The person model (footprint.json, D-033) and check mode. */
  person?: PersonView;
  recent?: LocateStep[];
}

/** Who is walking: the walk vote so far, after each fingerprinted step (`locate_walker`). */
export interface LocateWalker {
  type: 'locate_walker';
  index: number;
  walk: number;
  /** A pseudonym, "unknown" (below the confidence threshold), or null without a scored step. */
  walker: string | null;
  confidence: number | null;
  /** Mean step probability per enrolled walker over the walk. */
  p: Record<string, number>;
  /** The last step's probabilities, in the model's class order. */
  step_p: number[] | null;
  steps: number;
  scored_steps: number;
  cadence_spm: number | null;
  pace: Pace | null;
}

export type CheckOutcome = 'right' | 'unknown' | 'wrong' | 'too_short';

/** One walk scored in check mode (`locate_check`, and `person.check.walks`). */
export interface LocateCheckRow extends Omit<LocateWalker, 'type' | 'index' | 'step_p'> {
  type?: 'locate_check';
  t: string;
  truth: { person: string | null; pace: Pace | null };
  outcome: CheckOutcome;
  pace_right: boolean | null;
}

export interface CheckTally {
  right: number;
  unknown: number;
  wrong: number;
  too_short: number;
  pace_right: number;
  pace_n: number;
  by_person: Record<string, { right: number; unknown: number; wrong: number }>;
}

export interface EnrolCounts {
  walks: number;
  steps: number;
  slow: number;
  normal: number;
  fast: number;
}

/** The last refit (POST /api/locate/enrol/refit). */
export interface RefitState {
  state: 'idle' | 'running' | 'done' | 'error' | 'restored';
  error?: string;
  t?: string;
  source?: 'here' | 'here+day1';
  steps?: number;
  walks_here?: Record<string, number>;
  unknown_threshold?: number;
  heldout_all?: { walks: number; accuracy: number };
  /** The walks enrolled here, each held out once: right / unknown / wrong under the new threshold. */
  heldout_here?: { walks: number; right: number; unknown: number; wrong: number };
  pace?: string;
  files?: string[];
}

/** One walk that ended in enrol mode (`locate_enrol`, and `person.enrol.last`). */
export interface EnrolWalk {
  t: string;
  walk: string;
  person: string;
  pace: Pace | null;
  steps: number;
  fingerprinted: number;
  cadence_spm: number | null;
  /** False when it had fewer than 2 fingerprinted steps. */
  kept: boolean;
}

export interface PersonView {
  model: {
    loaded: boolean;
    classes: string[];
    unknown_threshold: number | null;
    steps: number | null;
    /** "day1" (enrolled from recordings), "here" or "here+day1" (refit on the Locate page). */
    source: string | null;
    fitted: string | null;
    error: string | null;
  };
  enrol: {
    person: string | null;
    pace: Pace | null;
    counts: Record<string, EnrolCounts>;
    last: EnrolWalk | null;
    min_walks: number;
    refit: RefitState;
    can_undo_refit: boolean;
  };
  /** names.json on this machine (pseudonym -> name); never stored anywhere else. */
  names: Record<string, string>;
  current: LocateWalker | null;
  skipped: number;
  check: { truth: { person: string | null; pace: Pace | null }; tally: CheckTally; walks: LocateCheckRow[] };
}

export const STRANGER = 'stranger';

/** A pseudonym as a person reads it: the local name when names.json has one, "P1 (name)" style otherwise plain. */
export function personWord(p: string | null | undefined, names: Record<string, string> | undefined): string {
  if (p == null) return '–';
  if (p === 'unknown') return 'Unknown walker';
  if (p === STRANGER) return 'Stranger';
  const n = names?.[p];
  return n ? `${n} (${p})` : p;
}

export interface LocateStep {
  type: 'locate_step';
  id: number;
  index: number;
  epoch: number;
  side: Side;
  /** first: one geophone heard it clearly first; louder: no clear timing, but 1.5 times louder on one side. */
  reason: 'first' | 'louder' | 'same';
  /** Majority of the walk's last three steps. */
  walk_side: Side;
  walk_steps: number;
  /** Steps per minute over the walk's last steps; null below 3 steps (D-030). */
  walk_cadence_spm?: number | null;
  /** null without a cadence or before the pace is calibrated. */
  walk_pace?: Pace | null;
  /** The pseudonym the walk vote named, or "unknown"; null while the Lab has no person model (D-029). */
  walker?: string | null;
  tau_s: number;
  /** How much earlier the side's geophone heard it (0 unless `reason` is first). */
  lead_s: number;
  cc: number;
  amp: [number, number];
  ratio: number;
  /** The two geophones move alike (rig health; the rule does not use it). */
  agree: boolean;
  t?: number;
}

export const SIDE_WORD: Record<Side, string> = { left: 'LEFT', right: 'RIGHT', same: 'FRONT, BACK or FAR' };
export const REASON_TEXT: Record<LocateStep['reason'], string> = {
  first: 'heard first on that side',
  louder: 'much louder on that side',
  same: 'no clear difference',
};

export type Pace = 'slow' | 'normal' | 'fast';
export const PACE_WORD: Record<Pace, string> = { slow: 'slow walk', normal: 'normal walk', fast: 'fast walk' };

/** Who walked and how fast, for example "P1 · fast walk (131 steps/min)", from the step event. */
export function walkerPace(s: LocateStep | null, calibrated: boolean): string {
  if (!s) return '';
  const who = s.walker == null ? 'Walker not known yet' : s.walker === 'unknown' ? 'Unknown walker' : s.walker;
  const spm = s.walk_cadence_spm;
  if (spm == null) return `${who} · pace after 3 steps`;
  const rate = `${Math.round(spm)} steps/min`;
  if (s.walk_pace) return `${who} · ${PACE_WORD[s.walk_pace]} (${rate})`;
  return `${who} · ${rate}${calibrated ? '' : ' (pace not calibrated yet)'}`;
}

/** A step the radar draws solid: heard first by at least this much (smaller leads are drawn hollow). */
export const CLEAR_LEAD_S = 0.3e-3;

/** The steps of the current walk (the newest `walk_steps` of the trail), oldest first. */
export function walkSteps(steps: LocateStep[]): LocateStep[] {
  const last = steps.length ? steps[steps.length - 1] : null;
  return last ? steps.slice(Math.max(0, steps.length - last.walk_steps)) : [];
}

/** How many of the walk's last three steps agree with its side, as "2 of 3"; '' before two steps. */
export function walkAgreement(steps: LocateStep[]): string {
  const walk = walkSteps(steps);
  const last = walk[walk.length - 1];
  if (!last || walk.length < 2 || last.walk_side === 'same') return '';
  const tail = walk.slice(-3);
  return `${tail.filter((s) => s.side === last.walk_side).length} of ${tail.length} steps`;
}

export const locateApi = {
  view: () => request<LocateState>('GET', '/api/locate'),
  swap: (swap_sides: boolean) => request<LocateState>('POST', '/api/locate/settings', { swap_sides }),
  saveBaseline: () => request<LocateState>('POST', '/api/locate/baseline', {}),
  clear: () => request<LocateState>('POST', '/api/locate/clear', {}),
  /** Check mode: who walks now (a pseudonym or "stranger"; null stops checking) and, optionally, the pace. */
  setTruth: (person: string | null, pace: Pace | null) =>
    request<LocateState>('POST', '/api/locate/check', { person, pace }),
  resetCheck: () => request<LocateState>('POST', '/api/locate/check/reset', {}),
  /** Enrol mode: who walks now (null stops enrolling); stops check mode. */
  setEnrol: (person: string | null, pace: Pace | null) =>
    request<LocateState>('POST', '/api/locate/enrol', { person, pace }),
  undoEnrolWalk: () => request<LocateState>('POST', '/api/locate/enrol/undo', {}),
  clearEnrol: () => request<LocateState>('POST', '/api/locate/enrol/clear', {}),
  refit: (withDay1: boolean) => request<LocateState>('POST', '/api/locate/enrol/refit', { with_day1: withDay1 }),
  undoRefit: () => request<LocateState>('POST', '/api/locate/enrol/undo-refit', {}),
};
