# Examples

These examples use the public client in `evalforgeservice.client`.

## Read the public leaderboard

No key is needed:

```bash
python examples/read_leaderboard.py
```

Set `EVALFORGE_API_URL` to use a local service instead of the live service.

## Submit a small run

Submitting costs model calls and judge calls. Use your own keys and start with a small task set:

```bash
EVALFORGE_API_URL=http://127.0.0.1:8000 \
EVALFORGE_API_KEY=your_submitter_key \
MODEL_API_KEY=your_model_key \
python examples/submit_run.py
```

Never commit a real key or paste one into an issue or pull request.

## Blind human review

[Grade one answer](blind_review.md) with a keyless local fixture or an existing service run.
