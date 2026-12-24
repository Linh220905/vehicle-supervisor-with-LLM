# research/: LA-Light research CLIs

Original LA-Light README (paper, framework, citation): [LA_LIGHT.md](LA_LIGHT.md).

The original command-line tools of LA-Light, kept as they were. They are not part of the web product
(the web runs simulations through `la_light/service`), except `analyze_tsc_results.summarize_tripinfo`, which
the service uses to summarise each run.

Run them **from the repository root, as modules** (so `la_light` is importable):

```bash
cp research/config.yaml.example config.yaml        # API key / model / endpoint (config.yaml is git-ignored)
python -m research.run_fixtime     --scenario 4way --event-config scenarios/4way/events/special_vehicles.yaml
python -m research.run_maxpressure --scenario 4way --event-config scenarios/4way/events/special_vehicles_accident.yaml
python -m research.run_llm_tsc     --scenario 4way --event-config scenarios/4way/events/special_vehicles_accident.yaml
python -m research.analyze_tsc_results results/a.tripinfo.xml results/b.tripinfo.xml
```

Paths to scenarios, config and results are resolved from the repository root (`la_light/runtime.PROJECT_ROOT`),
so the scripts work from this folder unchanged.
