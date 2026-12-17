-- MOCK34 (FB95, 2026-12-17): a supplier option sold in other units than its product (data/economics/products.json
-- `sku_sell_qty`: a single tea towel sold here as a pair of the same colour). NULL: the product's sell_qty. The cart line's
-- pack_qty, the order line's unit_sell_qty and so the supplier order (fulfillment.ts: qty × unit_sell_qty) read
-- COALESCE(v.sell_qty, p.sell_qty).
ALTER TABLE product_variants ADD COLUMN sell_qty INTEGER CHECK (sell_qty IS NULL OR sell_qty BETWEEN 1 AND 50);
