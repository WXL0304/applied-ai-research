# Applied AI research

![Applied AI research: short, sourced notes and repeatable experiments](docs/cover.png)

**[Overview](https://wxl0304.github.io/ai-skills-hub/research/)**

Short notes and small experiments on using AI in business work. Each note has a source list that a script checks, and each experiment can be run again.

Written by XLWave Labs with Claude.

## Contents

| Area | Item | Finding |
|---|---|---|
| Industry intelligence | [CORSIA unit supply](notes/corsia-unit-supply/README.md) | About 44 million units carried the needed label in early September 2026. IATA expects demand of 170 to 236 million for 2024 to 2026. |
| Workflow experiments | [Checking AI meeting minutes](experiments/minutes-checker/README.md) | A simple script finds facts that were never said. Word rules now also give hints about reversed decisions and swapped numbers, but found only 9 of 45 such errors in a blind test. |

Model and tool benchmarks, AI commercialization and technical notes will be added when there is something tested to report.

## Quick start

Python 3.10 or later, no packages to install.

```
git clone https://github.com/WXL0304/applied-ai-research.git
cd applied-ai-research
python -m unittest discover tests
python experiments/minutes-checker/run.py
```

## Method

- Research notes use primary sources first. Every figure is recorded in `evidence.csv` with its source, date and confidence.
- `tests/check_evidence.py` confirms that each figure in a note matches the source list. A person still has to open the source.
- Experiments state what failed, not only what worked.

## Limits

Notes are for information only and are not investment, legal or tax advice. Each reflects its own date and is not updated automatically.

## License

Code is under the [MIT License](LICENSE). Text is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Quoted figures belong to their sources.
