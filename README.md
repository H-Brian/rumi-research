# Rumi Robotics Research

We test how affordable robots learn, how to tell when a task succeeded and which new techniques help builders. [H-Brian](https://github.com/H-Brian) publishes the lab’s studies here.

[Research agenda](AGENDA.md) · [Lab Journal](https://rumirobotics.com/library/) · [Rumi Robotics](https://rumirobotics.com/)

## Emerging Technology

We borrow ideas from other fields and compare them with the simplest method a builder could use. Before a test, define the decision, baseline, independent outcome and stopping rule. Publish the cost, code, failures and limits alongside the result.

| Question | What we learned |
|---|---|
| [Which frames of a video should we keep?](https://github.com/H-Brian/nightbench/tree/main/experiments/frame_budget/) | At eight samples per second, regular spacing tracked settling more reliably than large visual changes in two simulations. |
| [Can a small model select robot skills?](https://github.com/H-Brian/nightbench/tree/main/experiments/model_specializer/) | A simple classifier led on direct commands and failed all 16 indirect instructions. |
| [Can a robot place a cube without a clock?](https://github.com/H-Brian/nightbench/tree/main/experiments/act_place/feedback/) | Recent joint movement helped in simulation. Adding a camera tracker did not improve placement in either batch. |

## Where work belongs

New exploratory studies, including agent evaluation and emerging methods, belong here. Each study should distinguish simulated trials, recorded examples and physical tests. Earlier code and data remain at their original links so published instructions still work.

[**Nightbench**](https://github.com/H-Brian/nightbench) is the lab’s open-source toolkit. A finding can become a tool when a builder can reproduce the check, understand its limits and use it to decide what to do next.

[Check a public dataset](https://rumirobotics.com/diagnose/) · [Inspect recordings locally](https://github.com/H-Brian/nightbench/blob/main/INSPECT.md)
