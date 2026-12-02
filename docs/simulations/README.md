# Simulated user experiments

Five invented students and five invented investors, played by a language model through [CrewAI](https://github.com/crewAIInc/crewAI), use a local copy of the platform and perform the experiment stories US016, US017 (H1), US021, US022 (H2), US023 (H3) and US035 (H4).

**These results are synthetic.** They help find broken flows and confusing screens. They do not replace the experiments with real users in `docs/experiments/` and do not validate any hypothesis. Do not copy them into the observation sheets.

## Run

CrewAI needs Python 3.10 to 3.13.

```bash
pip install -r requirements-simulation.txt
python -m simulation --dry-run        # checks everything, no model calls
```

Create a `.env` file (ignored by Git) with the model and the key of its provider:

```
SIMULATION_LLM=anthropic/<model id>
ANTHROPIC_API_KEY=...
```

Use `openai/<model id>` with `OPENAI_API_KEY`, or `gemini/<model id>` with `GEMINI_API_KEY`, for the other providers.

```bash
python -m simulation --only US035 --persona marina-escudero   # one session, to estimate the cost
python -m simulation                                          # all 30 sessions
```

A full run has 30 sessions, each limited to 25 agent iterations per instruction and 40 page requests; expect several hundred model calls. Use `--max-iter` and `--max-rpm` to limit it. Persona descriptions and the text of the local pages are sent to the provider. Telemetry and tracing of CrewAI are disabled.

Each experiment uses a new database in `simulation/.data/` and a server on 127.0.0.1, so development and deployed data are not touched.

The optional `US022-guided` task runs only with `--only US022-guided`. It asks students to reply and edit, like the Sprint 2 script, so it shows whether editing works, not whether students choose to edit.

## Results

| Run | Content |
|---|---|
| `20261202-101326` | All six experiments. US022 (unprompted): 4 of 5 replied, 0 of 5 edited. |
| `20261202-114811` | `US022-guided`: 5 of 5 replied and edited because the task asked for it. Not evidence for the 20% criterion of H2. |

`docs/simulations/<run>/` contains `students/<name>.md` (one per student), `students-summary.md`, `investors-summary.md`, `actions.jsonl` (every recorded request) and `run.json` (opinions and token usage).

- Counts come from `actions.jsonl`. Opinions and ratings are labelled as simulated.
- A US035 contact is a first chat message to an investor whose interests include Sustainability or Clean energy, fixed before the run. The Sprint 3 Design Studio expects it to start from a Message button on the investor profile; the route taken is visible in the actions.
- Response time of a model is not human time, so the 3-minute limit of US016 is not evaluated.
- Agents read text. Visual layout, avatars and JavaScript behaviour are not covered.
- Each session is independent: a participant does not remember earlier experiments.
