-- DYR-R2 (2026-12-24): why a call to a provider failed, so a refusal can be read afterwards.
-- k9: the seat call was refused with a 400 after 2 s, and nothing of the reason had been kept; the same request passed
-- 24 s later. `why` is the provider's own status word and message, cut to 160 characters and scrubbed of anything long
-- enough to be a key or a piece of a picture (providers.ts whyOf, emptyOf). It is for us only: no address hands it out.
ALTER TABLE room_design_calls ADD COLUMN why TEXT;
