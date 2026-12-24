/**
 * FB134: the zod schemas of the page's types, for the server and for a model's JSON (spec §3.2). The browser does not
 * load this file (the room pages carry no schema library, S13).
 */
import { z } from 'zod';
import { OBJECT_KINDS, REF_KINDS, ROOM_STYLES, ROOM_TYPES } from './types';
import { PHOTO_PROBLEMS, type RoomDiagnosis } from './diagnosis';
import { CLIENT_FAILS } from './check';
import { ICONS } from './icons';
import type { DiagnoseMeta, JobRequest, RunMeta } from './api';

export const PxSchema = z.object({ x: z.number().finite().min(-20_000).max(20_000), y: z.number().finite().min(-20_000).max(20_000) });
const Line = z.object({ a: PxSchema, b: PxSchema });
export const PxBoxSchema = z.tuple([z.number(), z.number(), z.number().positive(), z.number().positive()]);

const Sure = z.number().min(0).max(1);
const Hex = z.string().regex(/^#[0-9A-Fa-f]{6}$/);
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
        name_en: z
          .string()
          .max(90)
          .regex(/^[A-Za-z0-9 ,'-]*$/)
          .optional(),
        hidden: z.boolean().optional(),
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
  photo: z.enum(PHOTO_PROBLEMS).optional(),
  reference: Line.extend({ kind: z.enum(['sofa', 'table', 'bed', 'wall', 'door']) })
    .nullable()
    .optional(),
  light_colour: z.enum(['warm', 'neutral', 'cool']).optional(),
  tones: z.object({ wall: Hex.optional(), floor: Hex.optional(), sofa: Hex.optional() }).optional(),
  busy: z.boolean().optional(),
}) satisfies z.ZodType<RoomDiagnosis>;
/** the old name, for the job's code */
export const RoomAnalysisSchema = RoomDiagnosisSchema;

// ---------- DYR-R2: the server's requests (./api has the same shapes as plain types, for the browser) ----------

const ICON_IDS = ICONS.map((i) => i.id) as [(typeof ICONS)[number]['id'], ...(typeof ICONS)[number]['id'][]];
/** beside the photo of a diagnosis (`multipart/form-data`: `photo` and `meta`). Without the consent nothing is read */
export const DiagnoseMetaSchema = z.object({
  consent: z.literal(true),
  consent_version: z.string().min(4).max(20),
  focal35: z.number().min(10).max(200).nullable().optional(),
  style: z.enum(ROOM_STYLES).nullable().optional(),
}) satisfies z.ZodType<DiagnoseMeta>;

export const JobRequestSchema = z.object({
  seal: z.string().min(20).max(200),
  photo_sha: z.string().regex(/^[0-9a-f]{64}$/),
  diagnosis: RoomDiagnosisSchema,
  image: z.object({ w: z.number().int().min(200).max(4096), h: z.number().int().min(200).max(4096) }),
  focal35: z.number().min(10).max(200).nullable().optional(),
  height_cm: z.number().min(60).max(220).optional(),
  style: z.enum(ROOM_STYLES),
  ticks: z.array(z.enum(ICON_IDS)).max(ICON_IDS.length),
  width: z
    .object({ kind: z.enum(REF_KINDS), cm: z.number().min(20).max(1500), a: PxSchema.optional(), b: PxSchema.optional() })
    .nullable()
    .optional(),
  chosen: z.record(z.string().regex(/^icon:[a-z]+$/), z.string().max(120)).optional(),
  consent: z.literal(true),
  consent_version: z.string().min(4).max(20),
}) satisfies z.ZodType<JobRequest>;
const px = z.number().finite().min(0).max(20000);
export const RunMetaSchema = z.object({
  stage: z.enum(['clean', 'look']).optional(),
  again: z.array(z.enum(CLIENT_FAILS)).max(3).optional(),
  pasted: z
    .array(z.object({ n: z.number().int().min(1).max(40), box: z.tuple([px, px, px, px]) }))
    .max(40)
    .optional(),
  sizes: z
    .array(z.object({ n: z.number().int().min(1).max(40), ratio: z.number().min(0.2).max(5) }))
    .max(8)
    .optional(),
  only: z.array(z.number().int().min(1).max(40)).max(8).optional(),
  own: z.array(z.number().int().min(1).max(40)).max(8).optional(),
  drift: z
    .array(z.object({ n: z.number().int().min(1).max(40), dab: z.number().min(0).max(200) }))
    .max(8)
    .optional(),
}) satisfies z.ZodType<RunMeta>;
export const FailSchema = z.object({ codes: z.array(z.enum(CLIENT_FAILS)).min(1).max(3) });

export const JOB_STATES = ['queued', 'cleaning', 'rendering', 'checking', 'done', 'failed'] as const;
export type JobState = (typeof JOB_STATES)[number];
