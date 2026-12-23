/**
 * FB134: the zod schemas of the page's types, for the server and for a model's JSON (spec §3.2). The browser does not
 * load this file (the room pages carry no schema library, S13).
 */
import { z } from 'zod';
import { CHANGE_SCOPES, REF_KINDS, ROOM_STYLES, ROOM_TYPES } from './types';
import type { RoomAnalysis } from './providers';

export const PxSchema = z.object({ x: z.number().finite().min(-20_000).max(20_000), y: z.number().finite().min(-20_000).max(20_000) });
const Line = z.object({ a: PxSchema, b: PxSchema });
export const PxBoxSchema = z.tuple([z.number(), z.number(), z.number().positive(), z.number().positive()]);

/** what a vision model must answer: one JSON object of exactly this shape, or the analysis failed */
export const RoomAnalysisSchema = z.object({
  source: z.enum(['model', 'fake']),
  is_room: z.boolean(),
  has_people: z.boolean(),
  room: z.enum(ROOM_TYPES).nullable(),
  reference: Line.extend({ kind: z.enum(REF_KINDS) }).nullable(),
  wall: Line.nullable(),
  furniture: z.array(z.object({ kind: z.string().max(40), box: PxBoxSchema })).max(40),
  light: z.enum(['left', 'right', 'front', 'back', 'unknown']),
}) satisfies z.ZodType<RoomAnalysis>;

/** a job's request, beside the photo itself (`multipart/form-data`: `photo` and `meta`) */
export const RoomJobRequestSchema = z.object({
  room: z.enum(ROOM_TYPES),
  style: z.enum(ROOM_STYLES),
  scope: z.enum(CHANGE_SCOPES),
  reference: Line.extend({ kind: z.enum(REF_KINDS), width_cm: z.number().min(20).max(1500).nullable() }),
  wall: Line,
  height_cm: z.number().min(60).max(220),
  focal35: z.number().min(10).max(200).nullable(),
  /** the products the page chose and where it drew them: the server checks each again and prices it (spec §3.4) */
  items: z
    .array(
      z.object({
        product_id: z.string().max(120),
        variant_id: z.string().max(240),
        along: z.number().finite(),
        off: z.number().finite(),
        z: z.number().finite(),
      }),
    )
    .min(1)
    .max(8),
  /** the visitor agreed that the photo goes to an AI provider (spec §4): without it no job is made */
  consent: z.literal(true),
});
export type RoomJobRequest = z.infer<typeof RoomJobRequestSchema>;

export const JOB_STATES = ['queued', 'analyzing', 'rendering', 'checking', 'done', 'failed'] as const;
export type JobState = (typeof JOB_STATES)[number];
export const RoomJobViewSchema = z.object({
  id: z.string(),
  state: z.enum(JOB_STATES),
  /** why a job failed, in a code the page has words for */
  error: z.enum(['not_enabled', 'not_a_room', 'has_people', 'provider', 'gate']).nullable(),
  expires_at: z.string(),
  has_image: z.boolean(),
});
export type RoomJobView = z.infer<typeof RoomJobViewSchema>;
