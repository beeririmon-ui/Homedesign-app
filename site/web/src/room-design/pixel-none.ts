/** in the Artifact's build in place of pixel-spawn.ts: no picture is made there */
export const spawn = (): Worker => {
  throw new Error('no worker here');
};
