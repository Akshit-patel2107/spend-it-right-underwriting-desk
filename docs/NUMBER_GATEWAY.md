# NumberGateway™ Provenance Contract

Every quantitative number rendered in the **Spend It Right** UI is issued through `backend/number_gateway.py` with a signed `ProvenanceReceipt`:

```json
{
  "id": "rcpt-0001-C-053_p50",
  "value": 295400,
  "formatted": "295.4K",
  "unit": "views",
  "source": "model",
  "model_version": "intel-quantile-v1.0.0",
  "timestamp": "2026-12-30T07:48:07Z",
  "confidence_interval": [132000, 610000],
  "label": "SIM",
  "note": "Quantile GBDT P10=132.0K, P90=610.0K across 3 post(s)"
}
```

## LLM Numeric Guard (`LLMNumericGuard`)
1. The LLM receives ONLY pre-computed gateway-registered figures in its prompt context.
2. Every LLM response is scanned by `LLMNumericGuard.validate(text, allowed_numeric_strings)`.
3. Structural identifiers (`C-007`, `P10`/`P50`/`P90`, `v1.0`, `72h`, `SPF50`) are ignored; every quantitative number must match the gateway allow-list.
4. Any response containing an unverified numeric token is rejected, retried once with explicit violation feedback, and if still non-compliant falls back to the deterministic pre-verified summary template.
