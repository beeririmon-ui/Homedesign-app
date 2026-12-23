/**
 * FB134: the zod schemas of the page's types, for the server and for a model's JSON (spec §3.2). The browser does not
 * load this file (the room pages carry no schema library, S13).
 */
import { z } from 'zod';
import { CHANGE_SCOPES, OBJECT_KINDS, REF_KINDS, ROOM_STYLES, ROOM_TYPES } from './types';
import type { RoomDiagnosis } from './diagnosis';

export const PxSchema = z.object({ x: z.number().finite().min(-20_000).max(20_000), y: z.number().finite().min(-20_000).max(20_000) });
const Line = z.object({ a: PxSchema, b: PxSchema });
export const PxBoxSchema = z.tuple([z.number(), z.number(), z.number().positive(), z.number().positive()]);

const Sure = z.number().min(0).max(1);
/**
 * FB137 (spec 0.2 §4): what a vision model must answer about a furnished room: one JSON object of exactly this shape,
 * or the diagnosis failed and the visitor marks the room by hand. A model never writes `sample` or `manual`.
 */
export const RoomDiagnosisSchema = z.object({
  source: z.enum(['model', 'sample', 'manual']),
  is_room: z.boolean(),
  has_people: z.boolean(),
  room: z.enum(ROOM_TYPES).nullable(),
  objects: z
    .array(
      z.object({
        id: z.string().min(1).max(24),
        kind: z.enum(OBJECT_KINDS),
        label_he: z.string().max(60).optional(),
        box: PxBoxSchema,
        mask: z.array(PxSchema).min(3).max(400).optional(),
        confidence: Sure,
        rest: z.enum(['floor', 'wall', 'surface', 'ceiling', 'furniture']),
      }),
    )
    .max(60),
  structure: z.object({
    floor_line: Line.extend({ confidence: Sure }).nullable(),
    walls: z.array(Line).max(6),
    windows: z.array(PxBoxSchema).max(8),
    light: z.enum(['left', 'right', 'front', 'back', 'unknown']),
    floor: z.enum(['tile', 'wood', 'carpet', 'unknown']),
    ceiling_visible: z.boolean().nullable(),
  }),
  free: z.array(z.object({ kind: z.enum(['wall', 'corner', 'surface', 'ceiling']), box: PxBoxSchema, side: z.enum(['left', 'right']).optional() })).max(12),
  anchors: z.array(Line.extend({ kind: z.enum(['door', 'ceiling', 'tile', 'socket']), confidence: Sure })).max(12),
}) satisfies z.ZodType<RoomDiagnosis>;
/** the old name, for the job's code */
export const RoomAnalysisSchema = RoomDiagnosisSchema;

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
