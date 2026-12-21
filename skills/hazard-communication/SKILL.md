---
name: hazard-communication
description: Search OSHA 3636 (February 2013) for chemical labels, HazCom pictograms and their hazards, signal words, workplace labeling, and the HS85 and OXI252 examples. Use for questions about the historical OSHA brief and its illustrations.
---

# Hazard Communication

Search OSHA 3636 (February 2013) for labels and pictograms.

```bash
bash hazcom.sh "flame over circle"
```

Select a template from the three ranked results. After displaying the rendered
document, the CLI asks whether to open its images if it has any. Ctrl+C
interrupts the interaction.

In chat, search the Markdown sections in [HAZCOM.md](templates/HAZCOM.md).
Resolve image placeholders in first-appearance order using the template's
array in [hazcom.json](data/hazcom.json).

Treat the brief as historical guidance. Cite the edition, section and printed
page. For current duties, consult the current standard separately.

## Sources

- [OSHA 3636](https://www.osha.gov/sites/default/files/publications/OSHA3636.pdf)
- [29 CFR 1910.1200](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.1200)
