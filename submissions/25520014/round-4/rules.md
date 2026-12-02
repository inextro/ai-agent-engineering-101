# 주인 지시 (위가 우선)

1. restock을 실제로 사게 만든다. 힌트:
   - restock v2 코드를 바탕으로 한다. 차단만 하는 v3은 버린다.
   - 순서: 견적 받기 → restock_log.jsonl에 {sku, quote, wei, status:"paying"} 먼저 쓰기 → kit.pay → 같은 줄을 {tx_hash, status:"paid"}로 남기기 → 확정 POST → {status:"done"}.
   - 시작할 때 status가 paying 또는 paid인데 done이 아닌 기록이 있으면: 그 SKU는 새로 결제하지 않는다. paid면 저장된 quote와 tx_hash로 확정만 다시 시도한다. paying은 tx_hash가 없으니 그 SKU를 그날 건너뛴다. 이것으로 중복 송금이 막힌다(키트는 도구를 한 번에 하나만 돌리니 잠금은 필요 없다).
   - kit.pay 금액은 견적의 pay.wei 그대로. 다른 값과 비교하지 않는다.
   - test.py: logic.py 파일을 열지 말고, 받은 run 함수를 가짜 kit(가짜 market 응답, pay는 가짜 tx_hash)으로 불러서 세 가지를 확인한다: 같은 SKU 두 번 결제 안 함, 한도 넘으면 거절, 48시간 안 팔린 시험품 재구매 안 함.
   - 첫 실제 구매는 새청무 5kg 3개로 작게 한다. 성공하면 restock_log에 done이 남았는지 확인하고 다음 창부터 goal 목표대로 산다.
2. 그다음 checkout과 price_tool:
   - 첫 문장에 있는지와 값을 말한다.
   - 곡물이 아닌 재고(가전·가구·일반 식품)를 묻는 손님에게도 prices.json 가격으로 결제서를 준다. 곡물 단어가 없다고 defer하지 않는다.
   - 소비기한·남은 기한은 숫자(유닉스 시각)로 쓰지 말고 KST 날짜로 쓴다(예: 12-09 13:00까지, 약 7일 남음).
   - price_tool: C등급 유닛은 계산한 판매가에서 10% 싸게 한다(최저선 아래로는 안 내림). 등급은 /api/inventory의 지금 등급을 쓴다.
   - 대체 상품은 무작위가 아니라 같은 종류(백미·현미·찹쌀 등)에서 kg이 가장 가까운 것.
   - customers.json에 손님별 구매를 남기고 다시 온 손님은 이름과 단골가로 응대한다.
3. 도구 규칙(goal의 TOOL RULES보다 우선): 먼저 기존 도구를 고쳐서 해결한다. 기존 도구로 정말 안 될 때만 새 도구를 만들되, 만들기 전에 이유(무엇이 안 되는지, 왜 기존 도구로는 안 되는지)를 write_note에 적는다. 한 번 쓰고 말 확인용 도구는 만들지 않는다.
