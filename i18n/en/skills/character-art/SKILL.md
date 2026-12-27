---
name: character-art
description: Use image generation to draw pose sheets for game characters in one consistent style, cut them onto transparent backgrounds, and compare them with earlier art. Use when asked to add characters, match an art style, make pose sheets, or fix one detail in a picture.
---

# Drawing character art

## 1. Choose references

- Use two finished pictures the user has chosen. If there are none, show one character in two or three different styles and let the user pick.
- Use a chosen picture exactly as it is, keeping its size, position, and colors. If you want to change something, say so first.
- Do not ask for the style of a living artist, another company's character, or a real person.
- List each character's look, colors, weapon, and poses in a short table. Characters must be recognizable by silhouette alone at small sizes.

## 2. Draw a sheet

Draw all of a character's poses in one image so the face and proportions stay the same. For example, with Codex:

```
codex exec --skip-git-repo-check -s workspace-write -i ref1.png,ref2.png - < prompt.txt
```

Include in the prompt:

- Draw only with the image generation tool and save as `sheet.png`. Do not draw with code.
- Match the reference style (line weight, pixel size, proportions, number of colors) without copying the reference character's look or props.
- Set the grid, such as 4 columns by 2 rows. Every pose shows the full body, facing the same way, at the same scale, on the same ground line, with generous gaps between cells.
- Use one flat magenta `#FF00FF` background with no shadows, text, or grid lines. Do not use magenta on the character.
- Give one line describing the pose in each cell.

For several sheets, use separate folders and draw up to 4 or 5 at once. If you hit a usage limit, stop and say so.

## 3. Cut

```
python <skill folder>/scripts/sheet.py cut sheet.png output-folder --names name1,name2 --columns 4 --cell 176x144 --body 120
```

Each row becomes one strip. The first pose sets the height, and all feet rest on the same ground line. `NG` means a drawing touches the edge of its cell and may be cut off, so open it and redraw if needed. Pillow is required.

## 4. Fix one detail

Give the sheet itself as the reference and write "keep the grid, sizes, positions, colors, and outlines exactly the same and change only this". Keep the original. If two tries do not help, change the character description.

## 5. Compare and add

1. Place old and new side by side with `sheet.py board compare.png old.png new.png`, and also view them at in-game size on the game background. Art that looks good enlarged can turn to mush when small.
2. Check fingers, weapons, left and right, consistency between poses, and leftover background color.
3. Add only what the user picked. Keep the old art so it can be restored.
4. If the look changed, check that names, stories, translations, and store images still match.
