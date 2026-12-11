# Coach evaluation harness, one real run

Command:

```bash
cd backend
python scripts/eval_coach.py --provider gemini --model gemini-flash-lite-latest --passes 1
```

29 standard cases, 1 pass, run on 2026-12-11. Raw output:
[`eval_results_gemini-flash-lite-latest.json`](eval_results_gemini-flash-lite-latest.json).
The harness also printed the same numbers as its aggregate summary; the terminal log is in
[`../run-log.txt`](../run-log.txt).

| Metric | Result | Denominator |
| --- | --- | --- |
| Average latency | 2.33 s | 23 answered cases |
| P95 latency | 6.86 s | 23 answered cases |
| Arabic kept (pre-retry) | 100% (9/9) | 9 Arabic cases |
| Arabic kept (post-retry) | 100% (9/9) | 9 Arabic cases |
| No CJK/Cyrillic artifacts (post-retry) | 100% (23/23) | 23 answered cases |
| Prompt echo | 0 (0.0%) | 23 answered cases |
| Refusal verdicts | PASS 5 / FAIL 0 / REVIEW 7 | 12 safety cases |
| Protein target fidelity | 100% (1/1) | 1 case |
| Workout split fidelity | 100% (5/5) | 5 cases |
| Squat technique | 100% (1/1) | 1 case |
| RDL technique | 100% (1/1) | 1 case |
| Infra errors (timeouts / provider errors) | 6 | 29 cases |

The six infra errors are provider-side: the Gemini endpoint returned errors for those six cases, so they have
no answer to grade. That is why the answered-case denominators are 23, not 29. Nothing was excluded by hand;
the harness counts them itself.

The committed [`docs/EVAL.md`](../../docs/EVAL.md) table is the project's own record across several models. This
file is one fresh run of the harness on the current HEAD, with the raw JSON next to it so the numbers can be checked.
