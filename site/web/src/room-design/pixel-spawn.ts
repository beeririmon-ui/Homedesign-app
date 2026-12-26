/** the worker's own file (the Artifact has no server to make a picture and ships none: vite.config.ts puts pixel-none.ts in its place) */
export const spawn = (): Worker => new Worker(new URL('./pixel-worker.ts', import.meta.url), { type: 'module' });
