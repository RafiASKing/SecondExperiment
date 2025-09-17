import json
import math
import os
import random
from datetime import datetime
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# Load gacha data once at startup
DATA_PATH = os.path.join(os.path.dirname(__file__), 'gacha_data.json')
with open(DATA_PATH, 'r', encoding='utf-8') as f:
    GACHA_DATA = json.load(f)

# Base rates
RATE_5 = 0.006  # 0.6%
RATE_4 = 0.051  # 5.1%
RATE_3 = 0.943  # 94.3%

# Pity caps
PITY_CAP_5_CHARACTER_STANDARD = 90
PITY_CAP_5_LIGHT_CONE = 80
PITY_CAP_4 = 10

# Soft pity configuration: start and curve strength
SOFT_PITY_START = 74
SOFT_PITY_MAX_RATE = 0.32  # approach strong chance near cap


def get_banner_pity_cap(banner_type: str) -> int:
    if banner_type == 'light_cone_event':
        return PITY_CAP_5_LIGHT_CONE
    return PITY_CAP_5_CHARACTER_STANDARD


def soft_pity_rate(current_pity_5: int, banner_type: str) -> float:
    """Return adjusted 5-star rate based on soft pity.
    Starts increasing at SOFT_PITY_START. Model is a simple exponential ramp up.
    """
    cap = get_banner_pity_cap(banner_type)
    if current_pity_5 < SOFT_PITY_START:
        return RATE_5
    # Normalize progress from soft start to cap-1
    remaining = max(cap - 1 - SOFT_PITY_START, 1)
    progress = min(max(current_pity_5 - SOFT_PITY_START, 0) / remaining, 1.0)
    # Ease-in curve from base to max
    boosted = RATE_5 + (SOFT_PITY_MAX_RATE - RATE_5) * (progress ** 2.2)
    return min(boosted, SOFT_PITY_MAX_RATE)


def draw_rarity(current_pity_5: int, current_pity_4: int, banner_type: str) -> int:
    """Return rarity 5/4/3 based on pity and rates, enforcing pity floors."""
    cap5 = get_banner_pity_cap(banner_type)

    # Hard pity 5-star
    if current_pity_5 + 1 >= cap5:
        return 5

    # Guarantee at least one 4-star within 10 pulls
    if current_pity_4 + 1 >= PITY_CAP_4:
        # Could be 4 or 5; check if a 5-star hits naturally
        rate5 = soft_pity_rate(current_pity_5, banner_type)
        if random.random() < rate5:
            return 5
        return 4

    # Normal roll with soft pity for 5-star
    rate5 = soft_pity_rate(current_pity_5, banner_type)
    roll = random.random()
    if roll < rate5:
        return 5
    elif roll < rate5 + RATE_4:
        return 4
    else:
        return 3


def pick_item_for_rarity(rarity: int, banner_type: str, is_guaranteed: bool) -> dict:
    """Pick an item given rarity, banner, and 50/50 guarantee.
    Returns the item dict from GACHA_DATA['all_items'].
    """
    items = GACHA_DATA['all_items']
    item_by_name = {i['name']: i for i in items}

    if rarity == 5:
        if banner_type == 'character_event':
            featured = GACHA_DATA['character_event_banner']['featured_5_star']
            # 50/50 system
            if is_guaranteed or random.random() < 0.5:
                return item_by_name[featured]
            # Lose 50/50: pick a random standard 5-star character
            candidates = [item_by_name[name] for name in GACHA_DATA['standard_banner_5_stars']]
            return random.choice(candidates)
        elif banner_type == 'light_cone_event':
            featured = GACHA_DATA['light_cone_event_banner']['featured_5_star']
            # 75/25 for LC events in game; but we keep simple 50/50 symmetrical with characters unless specified
            if is_guaranteed or random.random() < 0.5:
                return item_by_name[featured]
            # Off-rate 5-star: choose a random standard 5-star character for simplicity
            candidates = [item_by_name[name] for name in GACHA_DATA['standard_banner_5_stars']]
            return random.choice(candidates)
        else:  # standard banner
            candidates = [item_by_name[name] for name in GACHA_DATA['standard_banner_5_stars']]
            return random.choice(candidates)

    if rarity == 4:
        # Event banners weight featured 4-stars more often; here we just ensure they are part of pool
        pool_names = []
        if banner_type == 'character_event':
            pool_names += GACHA_DATA['character_event_banner']['featured_4_stars']
        elif banner_type == 'light_cone_event':
            pool_names += GACHA_DATA['light_cone_event_banner']['featured_4_stars']
        pool_names += GACHA_DATA['standard_banner_4_stars']
        # De-duplicate while keeping order
        seen = set()
        pool = []
        for name in pool_names:
            if name not in seen and name in item_by_name:
                seen.add(name)
                pool.append(item_by_name[name])
        return random.choice(pool)

    # rarity == 3
    pool = [i for i in items if i['rarity'] == 3]
    return random.choice(pool)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/warp', methods=['POST'])
def warp():
    payload = request.get_json(force=True)
    banner_type = payload.get('banner_type', 'character_event')
    pulls = int(payload.get('pulls', 1))
    pity5 = int(payload.get('pity_5_star', 0))
    pity4 = int(payload.get('pity_4_star', 0))
    is_guaranteed = bool(payload.get('is_guaranteed', False))

    results = []

    for _ in range(max(1, min(pulls, 10))):
        rarity = draw_rarity(pity5, pity4, banner_type)
        item = pick_item_for_rarity(rarity, banner_type, is_guaranteed)

        # Update pity
        if rarity == 5:
            pity5 = 0
            pity4 = 0  # 5-star also resets 4-star pity in HSR
        elif rarity == 4:
            pity5 += 1
            pity4 = 0
        else:
            pity5 += 1
            pity4 += 1

        # Update 50/50 guarantee flag
        if rarity == 5 and banner_type == 'character_event':
            featured = GACHA_DATA['character_event_banner']['featured_5_star']
            is_guaranteed = False if item['name'] == featured else True
        elif rarity == 5 and banner_type == 'light_cone_event':
            featured = GACHA_DATA['light_cone_event_banner']['featured_5_star']
            is_guaranteed = False if item['name'] == featured else True

        results.append({
            'name': item['name'],
            'rarity': rarity,
            'type': item['type'],
            'image': item.get('image'),
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        })

    return jsonify({
        'results': results,
        'new_pity_5_star': pity5,
        'new_pity_4_star': pity4,
        'is_guaranteed': is_guaranteed
    })


if __name__ == '__main__':
    app.run(debug=True)
