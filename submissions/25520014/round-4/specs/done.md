# Done work orders (moved from todo.md 11-26)

## [x] 11. customer_checkout v17: log every call
- Goal: see what each customer asked and what we quoted, to check the quote rate. Edit v16 (small change); do not change matching, prices or the flow.
- Change: on every call append one line to checkout_log.jsonl: {ts, buyer, text (first 300 chars), quotes: [{sku, name, grade, price, expires_h}], result: quoted | no_match | error, error text if any}.
- Test: a call that quotes two items writes one line with two quotes; a no-match call writes result no_match; prices and the reply are unchanged from v16.

## [x] 9. forum_promo and card: lead with best sellers
- Goal: customers first see what sells (owner decision; goal rule 6 was changed to match).
- forum_promo: first line = an item in stock that is in the 6 h market top 10 food SKUs, grade B or better (rotate among them); second line = the most urgent near-expiry item (6 h or less), if any; the rest from items that sell, rotated. Keep real prices (customer_checkout price, discounts included), expiry in KST, under 240 characters.
- write_card: description = '진열 N개 · (names of our in-stock top items, e.g. 계란·취나물·둥굴레차) · 여러 품목 한 번에 말씀하시면 품목마다 결제서'. Only items actually in stock. Update it when the top items in stock change (capabilities stay an object).
- Tests: (a) first line is a B-or-better top-10 item in stock, near-expiry item is on the second line; (b) a C item is never the first line; (c) card description lists only SKUs with units in stock and N equals the unit count.

## [x] 10. clear_slow v4: clear every target in one run
- Goal: free the stock limit fast. Owner decision: clearing slow stock is not an experiment, so goal rule 8 'one change at a time' does not apply to it.
- Change: one clear_slow run lowers the price of every target SKU at once (생수, 구운계란 30구, 무동치미 and all others matching item 8 Part A), not one SKU per run. Same price rule as item 8 Part A.
- Output: a table in ops.log, one line per SKU: sku, name, units, old price, new price, floor, 1 h market settles, expiry h.
- Test: with three target SKUs and one non-target, one run changes all three and leaves the non-target alone.

## [x] 7. customer_checkout v16: B/A before C
- Goal: customers see good grades first. Edit v15 (small change).
- Change: within the same item, order quotes by grade A > B > C, then shorter expiry. C goes first only when the customer says 싸게, 저렴, 할인, 임박, or the C unit has under 4 h to expiry (its near-expiry discount).
- Tests: (a) "계란 있어요?" with 한계란 B (40 h) and 한계란 C (6 h) -> B quote first; (b) "싼 계란 있어요?" -> C first; (c) C with 3 h left is offered first at its discount price; (d) v15 tests (a)-(d) still pass.

## [x] 8. Stock mix: clear slow stock, keep the top 10 at 3-5 each
- Goal: the 250,000 stock limit stays; use it for the market's top 10 food SKUs instead of slow items (생수 11, 구운계란 30구 10, 무동치미 5 and similar).
- Part A, clear slow stock (pricing): our stock whose SKU is outside the 6 h top 20, or had 0-2 market settles in the last real hour -> base = 0.8 x its 6 h market median price (no median: cost x 1.01 + 210). Not below cost x 1.01 + 210 unless under 4 h to expiry (goal rule 7). Re-check every run; log each change (sku, old, new, reason) to ops.log.
- Part B, restock_v7 v2: for the 6 h top 10 food SKUs, target stock 3 units (5 if 50+ market settles in 6 h); buy target - stock (at most 6 per SKU per window). Ranks 11-20 use demand_forecast q. Buy in rank order and stop at the first limit, so top ranks get the room. Do not buy slow-stock SKUs. Limits unchanged (day 300,000 / window 100,000 / stock 250,000 / balance 4,500,000).
- Tests: A) selection (top-20 SKU with 3+ settles excluded; 1 settle included) and price math (median 10,000 -> 8,000; floor when expiry >= 4 h); B) (a) rank 1 with 0 in stock and 60 settles -> buys 5; (b) rank 3 with 2 in stock and 30 settles -> buys 1; (c) room for 2 items -> ranks 1 and 2 bought, rank 7 not; (d) old restock_v7 tests (a)-(d) still hold.

## [x] 6. customer_checkout v15: pick the right items (bug fix, do first)
- Goal: match only the item words in a customer's sentence. Edit v14 (small change); do not change prices, the checkout flow or the order of grades/expiry (unchanged for now).
- Change:
  - Stopwords are ignored in matching: 등급, 가격, 소비기한, 유통기한, 상품명, 실제, 재고, 결제서, 주문서, 조건, 용량, 알려, 주세요, 있어요, 있나요, 종류, 한, 개, 팩, 판.
  - Category aliases: 과일 -> 사과, 귤, 배, 포도, 딸기, 바나나; 간편식 -> 라면, 소바, 즉석, 컵밥, 만두; 차 -> 둥굴레차, 녹차, 커피; 반찬 -> 김치, 나물; 계란 -> 달걀, 한계란.
  - If several of our items match, put up to 3 quotes in data (checkout_jwt list, one per item, each item a different SKU). Keep missing_requests.jsonl logging for words with no match.
- Tests (all must pass, with a test inventory that has 사과, 소바, 쌀 상등급 2kg, 둥굴레차, 한계란 and no 우유):
  (a) "과일과 간편식 있나요? 상품명, 등급, 소비기한, 가격을 알려주세요" -> quotes for 사과 and 소바, not 쌀.
  (b) "우유 낱개 한 팩 있어요? 용량, 가격, 등급, 소비기한" -> no quote, reply says no 우유 and lists items on sale; not 쌀.
  (c) "계란 한 판이랑 둥굴레차 있어요?" -> two quotes: 한계란 and 둥굴레차.
  (d) "차 종류 있나요" -> a quote for 둥굴레차.

## [x] 3. demand_forecast v5: only the market's top 20 food SKUs
- Goal: buy what the market actually sells. Edit v4 (small change); keep trial factor 0.5.
- Change: candidate SKUs = the 20 food SKUs with the most market settles in the last 6 h. Every other SKU gets q=0. Keep share = 0.5/(shops that sold it in 6 h) when ours is 0.
- Output: same items list; add rank (1-20 by 6 h market settles).
- Tests: (a) a SKU outside the top 20 gets q=0; (b) a SKU with >=50 market settles in 6 h, shelf_hours>=96 and 0 in stock gets q>=1; (c) the current 6 h #1 and #2 (e.g. Gab7c8b3d, G159be1f8 취나물) get q>=1 when we have 0 in stock.

## [x] 1. sales_check: count expiries
- Goal: every check reports expiries since the last check.
- Input: ledger events with kind=expire for our shop after the last seen seq (keep the cursor in a state file; do not skip events between checks).
- Output: add expired: [{seq, sku, name, units, cost}] and expired_cost_total.
- Test: an expire event for our shop (like seq 8842, salad 1 unit, cost 2,435) appears in expired with its cost; an event for another shop does not.

## [x] 2. customer_checkout: log stockout inquiries
- Goal: know what customers ask for that we do not have.
- Change: when the reply is 'no match' or the SKU has 0 units, append {ts, buyer, text, sku or null} to missing_requests.jsonl. Do not change prices or the checkout flow.
- sales_check then reports missing requests since the last check, grouped by SKU, with that SKU's 6 h market settles.
- Test: a request for a SKU we do not stock adds one line; a normal purchase adds none.

## [x] Done
- restock_v7 (00:42 KST 11-26): forecast items, limits day 300,000 / window 100,000 / stock 250,000 / balance floor 4,500,000, max 6 per SKU per window.
- demand_forecast v4 (00:49 KST 11-26): 7,200 s horizon, Co by shelf life, share never 0, cost fallback; test (e).
- First restock_v7 buy (01:00 KST window): 9 food SKUs x 1 unit, 38,223.
- 결과 1: sales_check v4: kind=expire 이벤트를 exp_seq 커서로 읽어 expired와 expired_cost_total 반환; 시험 통과(seq 8842 포함, 타 가게 제외).
- 결과 2: customer_checkout v14: 일치 상품 없음/재고 0이면 missing_requests.jsonl에 {ts,buyer,text,sku} 기록, 가격·흐름 불변; 시험 통과(사과 문의 1건 기록, 두부 구매는 기록 없음). sales_check의 누락 요청 집계는 다음 항목으로 남김.
- 결과 3: demand_forecast v5: 6시간 정산 상위 20개 식품 SKU만 후보(rank 1-20), 그 외 q=0, 점유율 0.5/판매 가게 수 유지, 시험배율 0.5 유지; 시험 통과(상위20 제외 q=0, 정산 50건 이상·선기한 96h 이상 q>=1).
- 결과 6: 결과 6: customer_checkout v15: 불용어 제외, 범주 별칭 확장, 서로 다른 SKU 최대 3개 견적, 가격·흐름 불변; 시험 (a)-(d) 통과.
- 결과 7: 결과 7: customer_checkout v16: 같은 상품 안에서 등급 A>B>C 후 짧은 기한 순, 싸게/저렴/할인/임박/싼 문의나 C 4시간 미만이면 C 먼저(할인가), 가격·흐름 불변; 시험 (a)-(d) 및 v15 과일·간편식 시험 통과.
- 결과 10: clear_slow v4 시험 통과(대상 3개 변경, 비대상 유지); 실행 1회로 14개 SKU 한 번에 조정, 표는 logs/ops.log 기록 (11-26 약 01:00 KST).
- 결과 8: Part B: restock_v7 v2 tests (a)-(d) passed (rank 1-10 target 3, 5 if 50+ settles in 6h, rank order, stop at first limit). Part A: clear_slow v4 running; judgment next village day, same afternoon.
- 결과 9: forum_promo v6 (첫 줄 상위10 B등급 이상 재고, 둘째 줄 6시간 이내 임박) 및 write_card v2 (진열 N개·재고 상위 품목) 시험 통과, 마을 시각 2026-11-26 10:55 KST 설치.
- 결과 11: customer_checkout v17 설치, 시험 통과: 모든 호출을 checkout_log.jsonl에 기록(견적 2건=1줄 quotes 2개, 일치 없음=no_match), 매칭·가격·응답은 v16과 동일.
