---
name: game-balance
description: Run hundreds of games with bots to tune difficulty and numbers, and find where beginners get stuck or where one strategy beats everything. Use for difficulty tuning, balancing, or feedback that a game is too easy or too hard. Use simulation-test to check that the calculations themselves are right.
---

# Tuning game difficulty

## 1. Goals first

Instead of "make it fun", agree on goals you can measure. Examples: a first-time player does not lose within 5 minutes, an experienced player wins 30 to 50% of the time, and no strategy beats another by more than 10 points. Record the goals and current values in the design document.

## 2. Prepare for fast runs

- Separate the rules from the screen so games run without graphics. Keep all numbers in one file and fix the random seeds.
- Use several bots: random, beginner, **a slow beginner that acts only once every few seconds**, expert, and bots that push a single strategy. A strong bot alone misses where people get stuck.
- Make sure bots follow the rules and do not use information a player cannot see.

## 3. Measure

- Compare before and after on the same seeds.
- The error of a win rate is roughly ±(100÷√games) points: ±10 for 100 games, ±5 for 400, ±2 for 2,500. For the difference between two rates, multiply by 1.4. Do not call anything smaller a change.
- Look beyond the win rate. Record where and why games were lost, how long they took, and how often each strategy was chosen.
- Run settings in parallel, but not more than the computer has cores. Find the direction with few games, then remeasure only the values you intend to keep with many.

## 4. Adjust

1. Change one thing at a time. If changes belong together, also measure with each one left out.
2. If most losses come from one place, fix that place first. Lowering the overall difficulty makes the later game dull.
3. If a single-strategy bot does best, the game has one right answer. Before weakening that strategy, add situations where the others are useful.
4. After changing early-game numbers, always measure the slow beginner again.
5. After changing numbers, check that help text, tutorials, and store descriptions still match.

## 5. Report

Show before and after in a table, with the number of games and the error. Say that bot results are estimates. Bots cannot measure fun or confusion, so also suggest what to ask a few real players.
