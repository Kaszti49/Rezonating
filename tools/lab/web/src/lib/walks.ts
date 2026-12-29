// Walks page (WEB_API.md section 17): types, REST calls and the choices of the home set. The state arrives as the
// cached `walks` event.
import { request } from './api';
import type { RecordResult, SensorEntry } from './types';

export type WalkPace = 'slow' | 'normal' | 'fast';

export interface WalkPass {
  id: number;
  n: number;
  start_s: number | null;
  /** From the first to the last step. */
  walk_s: number;
  peak_mv: number;
  /** Samples at full scale since the pass before. */
  clipped: number;
}

export interface WalksView {
  type: 'walks';
  state: 'off' | 'countdown' | 'recording' | 'finishing' | 'done' | 'failed';
  session: string | null;
  target: number;
  done: number;
  go_in_s: number | null;
  in_pass: boolean;
  level_mv: number | null;
  threshold_mv: number | null;
  clipped: number;
  /** Activity too short to be a walk. */
  ignored: number;
  passes: WalkPass[];
  form: { room: string; floor: string; surface: string; persons: string[]; footwear: string; pace: WalkPace } | null;
}

export interface WalkForm {
  site: string;
  room: string;
  floor: string;
  surface: string;
  footwear: string;
  persons: string[];
  shoes: boolean;
  pace: WalkPace;
  sensors: SensorEntry[];
}

export interface RecordedWalk {
  session: string;
  floor: string | null;
  surface: string | null;
  footwear: string | null;
  pace: WalkPace | null;
  person: string | null;
  passes: number;
  simulated: boolean;
}

export const walksApi = {
  recorded: () => request<{ recorded: RecordedWalk[] }>('GET', '/api/walks/recorded'),
  start: (form: WalkForm) => request<WalksView>('POST', '/api/walks/start', form),
  stop: () => request<RecordResult>('POST', '/api/walks/stop'),
  undo: () => request<WalksView>('POST', '/api/walks/undo'),
};

export const SITE = "Kaszti's Home";
export const FLOORS = [
  { room: 'first floor', floor: 'first floor', surface: 'laminated wood', label: 'First floor · wood' },
  { room: 'ground floor', floor: 'ground floor', surface: 'laminated wood', label: 'Ground floor · wood' },
  { room: 'ground floor tiles', floor: 'ground floor', surface: 'tiles', label: 'Ground floor · tiles' },
];
export const FOOTWEAR = [
  { name: 'barefoot', shoes: false },
  { name: 'socks', shoes: false },
  { name: 'slippers', shoes: true },
  { name: 'normal shoes', shoes: true },
  { name: 'boots', shoes: true },
];
export const PACES: WalkPace[] = ['slow', 'normal', 'fast'];
export const TARGET = 10;
/** One bare geophone, no case (since 2026-12-29): it is the origin, and the line runs 1 m in front of it. */
const ONE: SensorEntry[] = [{ stream: 'adc_raw', ch: 0, position_m: [0, 0], mount: 'bare' }];
/** Two geophones in the rig case (docs of 2026-12-14): 123 mm apart, right one first. Still what the simulator is. */
const TWO: SensorEntry[] = [
  { stream: 'adc_raw', ch: 0, position_m: [0.0615, 0] },
  { stream: 'adc_raw', ch: 1, position_m: [-0.0615, 0] },
];
export const sensorsFor = (nCh: number): SensorEntry[] => (nCh === 1 ? ONE : TWO);
/** x2 (600 mV full scale) did not clip fast boots on 2026-12-14; x8 and x16 did. */
export const GAIN = 2;
