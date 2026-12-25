/** MOCK1: the tour's engine and effects, one chunk, loaded after the door is painted (tour/TourPage.tsx) */
import { choicesSettled } from './choices';
// MOCK35 (FB112): the first frame opens on the owner's choices kept on the server (at most SYNC_WAIT_MS of waiting;
// main.tsx began the request at the start, so it is usually in already)
await choicesSettled();
export { LEGACY, TourEngine } from './engine';
export { adopt, collect, doorPush, enter, leave, reveal, select, show, style, swap } from './fx';
/** MOCK2: the counters of every effect, which the tests and the evidence read (tour/metrics.ts) */
export { metrics } from './metrics';
