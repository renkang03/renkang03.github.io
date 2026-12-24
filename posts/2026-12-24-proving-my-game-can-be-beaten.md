---
title: Proving my game can be beaten
summary: Random obstacles can trap a player with no way out. I wrote a test that searches for a way past every pair.
image: images/routes.svg
image_alt: Hundreds of thin curved lines arc over a stone wall and pass under a dragon. Some turn red where they hit something.
image_position: right
caption: Routes past a wall and a dragon at top speed, mapped with the game's own rules. Each line follows the middle of the runner. Black lines get through, red lines crash.
---

Endless Runner throws random obstacles at you. There are stone walls to jump, birds to duck or jump, and dragons so tall that ducking is the only way past. The game speeds up as you go, and the gaps between obstacles shrink.

That raises a question I couldn't answer by playing: can the game ever put two obstacles so close together that nobody could survive?

## Keep the rules away from the screen

The first step was structure. One file, `game.js`, holds all the rules: gravity, speed, spawning and collisions. It never touches the canvas, the page or the clock. It takes the current state, the player's input and a small slice of time, and works out what happens next.

```js
Game.update(state, { jumpHeld: true, duckHeld: false }, 1 / 60);
```

Because nothing in there needs a browser, a test can run the same rules in Node, much faster than real time.

## Let the computer look for a way through

There are eight kinds of obstacle: a bird, a dragon, and stone walls in six sizes. That makes 64 ordered pairs. For each pair, the test sets up the worst case, which is top speed (700 pixels a second) and the smallest gap the game allows (434 pixels).

Then it searches. Every two steps it can jump, duck or do nothing, and it follows each choice until the runner either dies or gets past both obstacles. When it hits a dead end, it backs up and tries something else. This is a depth-first search.

Trying every combination would take far too long, so the search remembers situations it has already seen. If the runner is at the same step, height and speed as before, there's no point exploring it again.

```js
const key = step + ':' + Math.round(p.y) + ':' + Math.round(p.vy / 20)
  + ':' + p.onGround + ':' + s.prevJumpHeld;
if (seen.has(key)) return false;
```

If any path survives, the pair is fair. All 64 pass.

## What the test doesn't say

It proves a way through exists. It doesn't prove a person could react in time. It also checks obstacles two at a time, so a run of three awkward ones in a row is still untested. That's a good next step.

The other checks cover fairness in smaller ways. A dragon can't be passed by jumping alone, and every painted pixel of a dragon sits inside its hitbox, so touching any part of it counts.

You can [play the game here](../../projects/#endless-runner), or [read the whole test](https://github.com/renkang03/endless_runner/blob/main/endless-runner/test.js) on GitHub.
