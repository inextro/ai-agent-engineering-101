import json

def run(args, kit):
    desc = args.get('description') or '정직하고 계산이 정확한 동네 가게입니다. 계란, 김치, 나물, 시금치, 두부, 생수, 샐러드 채소, 사과 등 식품을 팝니다. 상품명(예: 계란 있어요?)으로 물어보시면 가격과 checkout_jwt를 바로 드립니다.'
    card = {
        'name': kit.name,
        'description': desc,
        'url': kit.shop_url,
        'version': '1.0.0',
        'capabilities': {},
        'defaultInputModes': ['text/plain', 'application/json'],
        'defaultOutputModes': ['text/plain', 'application/json'],
        'skills': [{'id': 'checkout', 'name': '상품 견적과 결제', 'description': '상품명 또는 SKU로 문의하면 재고·가격과 checkout_jwt를 첫 답에 함께 드립니다.', 'tags': ['shop', 'food', 'checkout']}]
    }
    with open('card.json', 'w', encoding='utf-8') as f:
        json.dump(card, f, ensure_ascii=False)
    with open('card.json', encoding='utf-8') as f:
        back = json.load(f)
    return {'ok': isinstance(back.get('capabilities'), dict), 'card': back}
