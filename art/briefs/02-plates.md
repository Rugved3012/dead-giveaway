# Brief 2 for Codex: the room the game is played in

The first look is excellent. `art/concept/table.png` now becomes the real game screen: the picture is the room, and the game draws
everything that moves on top of it (cards, chips, words on the paper, pens). So we need clean versions of that exact picture.

Read `DESIGN.md` first. You own `art/` only. Do not commit, do not install anything. Use your image generation tool and always EDIT from
`art/concept/table.png` (and from your own accepted plate), so camera, table, lamp, suitcase and light stay in the same place.
Save as PNG in `art/plates/`, 16:9, the largest size you can, all exactly the same size.

1. `empty.png`: the same room and table with nobody in the seat. Remove every card, every chip and the person. Baize empty and clean.
   The suitcase stays exactly where it is, but its paper is blank grid paper with no lines on it, and the four pen arms are gone,
   leaving the small round pivots. Keep the paper's shape, folds and shadow.
2. `vera.png`, `duke.png`, `mina.png`, `otto.png`: `empty.png` plus that person from `art/concept/<name>.png` in the seat across the
   table. Same face, clothes and light as in their portrait. Both forearms on the leather rail, hands flat on the baize to the left and
   right with a gap of about two cards between them. No cards, no chips. The person is the same size as Vera in `table.png`.
3. For each person two small changes of their own plate, with everything else unchanged:
   `<name>-blink.png` (eyes gently closed) and `<name>-talk.png` (mouth slightly open in the middle of a word, no smile, same head position).

Check yourself: lay each new plate over `empty.png` and look at the rail, the lamp and the suitcase corners. They should be in the same
place to within a few pixels. For blink and talk, the head must not move. Write `art/plates/check.py` (Pillow and numpy only, if they are
there) that measures the shift against `empty.png` in the suitcase area and against the person's own plate around the head, and
report the numbers. Redo what moved by more than 3 pixels or changed the face, up to four tries each. If a plate cannot be made to match,
say so plainly instead of hiding it. End with a short honest list of what is still weak.
