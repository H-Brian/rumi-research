# Research Briefs

What can you trust before you train a robot, change its settings or call a task complete? Each brief connects several experiments to one decision a builder can make.

[Read on Rumi Robotics](https://rumirobotics.com/research/briefs/) · [Lab Journal](https://rumirobotics.com/library/) · [Research agenda](../AGENDA.md)

## [Can AI teach a robot how its own body works?](robot-calibration.md)

A simulator sometimes predicted an arm’s movement more accurately with the wrong motor setting. That advantage faded when we changed the commands.

*SO-101 recordings and simulation*

## [Can AI tell whether a robot succeeded without watching it?](judging-success.md)

Video length alone matched 463 of 495 human ratings. A second AI check caught one mistaken approval but rejected 11 more good attempts.

*Public SO-101 recordings*

## [When does a robot’s attempt really end?](recording-end.md)

A person resetting the scene can make a successful placement look like a failure. Extra footage can also give the robot credit for a later movement.

*Two public recording collections*

## [Every command worked. Did the robot finish the job?](proof-of-completion.md)

In published simulation logs, 1,217 of 1,578 attempts failed the task even though every command reported success. What evidence would settle the question?

*Simulator logs, scripted cases and staged images*

## [Does every command have the right picture?](matching-pictures.md)

A wrist video opened normally but failed on 2,498 later requests. In separate controlled tests, even files with the right picture count could pair commands with the wrong images.

*Published recordings and controlled faults*

## [Should a robot learn from the moments when someone stepped in?](learning-from-corrections.md)

Keeping late corrections led to 42 more pickups in 512 simulated attempts. With an earlier handoff, the difference shrank to five.

*Public SO-101 recordings and simulated pickups*

## [How does a robot know when to let go?](timing-a-grasp.md)

A simulated arm carried a cube 83 times without completing a single placement. Giving the model a short history of its own movements helped it finish.

*Simulation with controlled timing changes*

## [Would another simulator give the same score?](simulator-scores.md)

Two simulators disagreed on 35 of 256 pushes. Changing the allowed distance by one centimeter reversed which one counted more hits.

*Matched MuJoCo and Bullet simulations*
