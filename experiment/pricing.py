"""Frozen OpenAI Standard list-price equivalent in USD. Never a subscription invoice."""
from collections import Counter, defaultdict

SOURCE = "https://developers.openai.com/api/docs/pricing"
AS_OF = "2026-12-19"
LONG_INPUT_THRESHOLD = 272000
LONG_MULTIPLIERS = (2, 2, 1.5)
WRITE_MULTIPLIER = 1.25
# USD per 1M tokens: uncached input, cached input, output. Long multipliers 2, 2, 1.5.
RATES = {
    "gpt-6.3-astra": (8, .4, 40),
    "gpt-6.2-astra": (8, .4, 40),
    "gpt-6.2-sol": (2, .1, 10),
    "gpt-6.1-terra": (1, .05, 5),
    "gpt-6.1-sol": (2, .1, 10),
    "gpt-6-astra": (10, 1, 50),
    "gpt-6-sol": (2, .2, 10),
    "gpt-6-luna": (.1, .01, .5),
    "gpt-5.6-sol": (5, .5, 30),
    "gpt-5.6-terra": (2, .2, 12),
    "gpt-5.6-luna": (.2, .02, 1.2),
}


def estimate(responses, session, qwen_in=0, qwen_out=0):
    groups = defaultdict(Counter)
    missing = set()
    for r in responses:
        model = r["model"]
        role = "main" if r["thread"] == session else "child"
        long = r["input_tokens"] > LONG_INPUT_THRESHOLD
        line = groups[role, model, "long" if long else "short"]
        cached, writes = r["cached_input_tokens"], r.get("cache_write_input_tokens",0)
        fresh = r["input_tokens"] - cached - writes
        output = r["output_tokens"]  # includes reasoning
        if min(fresh,cached,writes,output)<0:
            raise ValueError("Invalid input token breakdown")
        line.update(requests=1,uncached=fresh,cached=cached,cache_write=writes,output=output)
        if model not in RATES:
            missing.add(model)
            continue
        i,c,o = RATES[model]
        if long:
            i,c,o = (rate*factor for rate,factor in zip((i,c,o),LONG_MULTIPLIERS))
        line.update(input_usd=fresh*i/1e6,cache_read_usd=cached*c/1e6,
                    cache_write_usd=writes*i*WRITE_MULTIPLIER/1e6,output_usd=output*o/1e6)
    lines = []
    for (role,model,tier),line in sorted(groups.items()):
        amount = sum(v for k,v in line.items() if k.endswith("_usd"))
        lines.append(dict(role=role,model=model,tier=tier,**line,
                          usd=None if model in missing else round(amount,10)))

    def subtotal(role=None):
        selected = [l["usd"] for l in lines if role is None or role==l["role"]]
        return None if None in selected else round(sum(selected),10)

    return dict(source=SOURCE,as_of=AS_OF,standard_rates=RATES,assumed_cache_write="30m",
                usd_per_million_order=["uncached","cached","output"],
                long_above_input_tokens=LONG_INPUT_THRESHOLD,long_multipliers=LONG_MULTIPLIERS,
                cache_write_input_multiplier=WRITE_MULTIPLIER,
                lines=lines,unpriced=sorted(missing),main_usd=subtotal("main"),
                children_usd=subtotal("child"),api_equivalent_usd=subtotal(),
                qwen_local=dict(input=qwen_in,output=qwen_out,api_usd=0,
                                electricity_and_hardware_usd=None))


def columns(cost):
    return dict(main_usd=cost["main_usd"],children_usd=cost["children_usd"],
                qwen_api_usd=cost["qwen_local"]["api_usd"],api_equivalent_usd=cost["api_equivalent_usd"],
                unpriced_models="|".join(cost["unpriced"]),price_date=cost["as_of"])
