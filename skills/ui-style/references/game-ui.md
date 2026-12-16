# Game UI

Rules for HUDs, menus, inventories, shops, skill trees, character sheets, maps and other game screens. They add to the rules in `SKILL.md` and override the ones named under "Overrides".

## Keep text off the screen

Games show the least text they can. Players read icons, numbers, bars, color and position, and look up details only when they want them. A screen full of sentences reads like a form, not a game.

- A screen shows names, numbers, icons and bars. It does not show descriptions, rules or help paragraphs.
- Each fact the player needs goes into one of these channels. Pick the one that matches when the player needs it:
  - **Tooltip**: details of the thing under the cursor or the selection, such as an item's stats, a skill's effect or a status effect's duration. Shown on hover, on focus with a gamepad, or on long-press on touch.
  - **Tour**: a short guided pass the first time a screen or mechanic appears. It points at the real element, says one thing per step, and can be skipped. It runs once and can be replayed from the menu.
  - **Loading-screen tip**: one-line hints about mechanics and strategy, shown while the game loads or between runs.
  - **In-game dialog**: a character or the world tells the player, such as an NPC explaining the forge or a quest giver naming the goal. The rule arrives as part of the story, at the moment it matters.
- A fact that fits none of these is either not needed or belongs in a codex or help screen the player opens on purpose.
- Use an icon with a number instead of a label with a sentence. A sword icon and "12" beats "Attack power: 12 (increases damage dealt)". The tooltip carries the explanation.
- Show change by comparison, not by text. When the player hovers an item to equip, show the new value next to the old one with a green up arrow.
- Before you add a line of text to a screen, name the channel it should move to. Keep it on the screen only when the player needs it every time they look.

## Overrides

These rules in `SKILL.md` change for games.

- **Idle animation is allowed** when it carries game state: a low-health pulse, a cooldown sweep, a ready ability glowing, a quest marker, a timer. Decorative idle animation on menus is still out, except on the title screen.
- **Durations follow the moment.** Menu feedback stays at 150ms to 250ms. Rewards, level-ups, crits and hit-stop may run longer on purpose. Never make the player wait on an animation to act again. Let input skip it.
- **The `transform` and `opacity` rule applies only to DOM UI.** On a canvas or in an engine, the limit is the frame budget. UI work must not drop frames.
- **Reduced motion is an in-game setting**, with screen shake, flashes and camera bob each switchable. Default it from `prefers-reduced-motion` when the game runs in a browser.
- **Esc and the Start button open the pause menu** when no overlay is open. With an overlay open, they close it.
- **Destructive actions**: some actions cannot be taken back once the game moves on, such as selling an item mid-run or deleting a save. These get a confirm or a hold-to-confirm. Keep undo for menus that do not advance time, such as a loadout editor.
- **Semantic color tokens** serve colorblind palettes, not dark mode. Offer at least one colorblind mode and keep shapes or icons on every color-coded fact.

## Input

- Every screen works with mouse, keyboard and gamepad, and touch when the game ships on touch. Players must never need to switch devices to finish a screen.
- With a gamepad, one element always has focus and the focus is always visible. The D-pad moves focus to the nearest element in that direction.
- Show button prompts as icons of the device in use, and switch them the moment the player uses another device.
- Keep the same button for the same meaning on every screen: confirm, back, tab left, tab right.

## Layout

- Keep the HUD at the edges and corners, out of the play area. Put the most watched value (health, resources) where the eye already rests.
- Keep HUD elements inside a safe area: 5% inset from each edge for TV overscan, plus device notches.
- Size text for the farthest screen the game targets. A couch game needs larger text than a desk game.
- Make HUD text and icons readable over any scene: an outline, a shadow or a backdrop behind them.
- A canvas has no `aria-label`. Give each icon-only control a tooltip, and a text label in the settings screen for screen readers when the game supports them.
