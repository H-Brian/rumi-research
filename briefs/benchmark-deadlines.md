# How can 87 successes hide 16 changed outcomes?

*December 25, 2026 · Fetch and Meta-World simulations*

A simulated robot finished with the puck on target in 87 of 128 tries. We asked the simulator to calculate motion more often. The robot still scored 87, but eight wins and eight misses traded places.

## Why a tie can fool you

Imagine you want to find the starting positions that give your robot trouble. You might replay the misses, record better demonstrations there, and train again. If the simulator changes which attempts fail, that training plan changes even when the score stays flat.

In an earlier test, two simulators agreed on when an arm reached a target. Changing how they calculated motion pushed some reaches just past the deadline. We wanted to see whether this mattered on tasks other researchers use.

## What we changed between commands

In Fetch Slide, a simulated arm hits a puck toward a target. Every 40 milliseconds, the controller gets the current positions and speeds. Between commands, the simulator normally calculates motion 20 times. We tried 40 and 80 calculations in that same interval.

Each pair began with the same robot, puck, target, and first command. The trained controller stayed the same. It could react differently as the puck moved. We counted a success if the center of the puck was less than 5 centimeters from the target after 50 commands.

![Across two groups of 128 starts, eight losses and eight gains in the first, one loss and 24 gains in the second.](../studies/benchmark-deadlines/starts.svg)

Each square is one starting setup, in seed order. Comparing 2 ms with 0.5 ms, a plus marks a new success and a minus marks a lost one.

## What happened on 128 new starts

We decided in advance to repeat a task if both smaller physics steps changed at least one outcome in ten. Slide qualified. On a fresh set of starts, the smallest step turned 24 misses into successes and one success into a miss. This time the total rose by 23.

The table shows successes out of 128. A smaller step means the simulator updated motion more often.

| Physics step | First 128 | Next 128 |
| --- | ---: | ---: |
| 2 ms | 87 | 79 |
| 1 ms | 88 | 95 |
| 0.5 ms | 87 | 102 |

## How close were the misses?

We checked the distances after seeing the first result. In 21 of the 25 changed cases in the second group, both runs finished more than a millimeter from the pass line. In 12, each finished at least a centimeter from it.

Moving the scoring time one command earlier or later changed at most two outcomes in either group. Changing the definition of success mattered more. In the second group at the usual settings, the puck entered the target on 105 attempts. Only 79 were inside at the deadline.

## Which score should a builder use?

If the robot has to leave an object where someone can pick it up, check where it ends. An object can pass through the target and keep going. The public models by kuds report a different measure that rewards being close throughout the attempt. Our average on that measure barely moved in the second group, even as 23 more pucks finished inside.

Fetch Push and four Meta-World tasks stayed below our threshold. The four built-in Meta-World scripts reached the goal on all 50 starts per task at every setting. Those easy successes tell us little about a less reliable controller.

We used two collections of tasks in one simulator, MuJoCo. Even the two finer settings disagreed on 23 of the second 128 Slide attempts. We have no physical trials to tell us which setting better matches a real puck.

## What builders can do

Save each starting setup. When you change a simulator setting, replay the same starts. Count lost and gained successes separately before deciding which failures need more training.

[Study and code](../studies/benchmark-deadlines/) · [Paired runs](../studies/benchmark-deadlines/cases.csv) · [Results](../studies/benchmark-deadlines/results.json) · [Earlier two-simulator test](learned-redirection.md) · [Research briefs](README.md)
