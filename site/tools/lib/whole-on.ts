/** FB169: which rooms are in the whole-room form in this build (tools/tour/whole-rooms.json `enabled`, or HD_WHOLE_ROOMS). */
import { readFileSync } from 'node:fs';
import { sitePath } from './paths';
import type { RoomCfg } from './whole-rooms';

export type WholeCfg = { enabled: string[]; rooms: Record<string, RoomCfg> };
export const wholeCfg = (): WholeCfg => JSON.parse(readFileSync(sitePath('tools/tour/whole-rooms.json'), 'utf8')) as WholeCfg;
/** the rooms that are on */
export const wholeOn = (cfg: WholeCfg = wholeCfg()): string[] => {
  const env = process.env.HD_WHOLE_ROOMS;
  return env === undefined ? cfg.enabled : env.split(',').filter((x) => x && x !== 'none');
};
/** MOCK69: the frames they replace (`<frame>--<style>`): the old form's pictures of them are packed nowhere and never ship */
export const replacedFrames = (cfg: WholeCfg = wholeCfg()): Set<string> => new Set(wholeOn(cfg).flatMap((r) => Object.values(cfg.rooms[r]?.frames ?? {})));
