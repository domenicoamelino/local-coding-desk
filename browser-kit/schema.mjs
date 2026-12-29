import {z} from 'zod'
const step=z.object({
  action:z.enum(['contract','click','drag','fill','select','press','reload','inspect','check','capture','compare','console','restore','backdrop']),
  requirement:z.number().int().min(1).max(15).optional(),
  dialog:z.object({type:z.enum(['confirm','alert','prompt']),answer:z.enum(['accept','dismiss']),message:z.string().max(300).optional(),text:z.string().max(200).optional()}).strict().optional(),
  dx:z.number().int().min(-800).max(800).optional(),
  dy:z.number().int().min(-800).max(800).optional(),
  selector:z.string().min(1).max(400).optional(),
  value:z.string().max(512).optional(),
  property:z.string().max(100).optional(),
  expected:z.string().max(500).optional(),
  threshold:z.number().min(0).max(100).optional(),
  tolerance:z.number().int().min(0).max(255).optional(),
  label:z.string().max(200).optional()
}).strict()
export const schema=z.object({
  project:z.string(), goal:z.string().min(1).max(300),
  page:z.string().max(512).default('/'), width:z.number().int().min(320).max(1600).default(1280),
  session:z.enum(['fresh','start','continue','finish']).default('fresh'),
  final:z.boolean().default(false),
  steps:z.array(step).min(1).max(30)
}).strict()
