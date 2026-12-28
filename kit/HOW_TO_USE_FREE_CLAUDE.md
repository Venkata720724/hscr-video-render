# How to get the free Claude to make shot files (and what to do with them)

The free Claude never renders anything and never writes Python. It writes **one JSON shot file per video**. You paste that file into the notebook, and the notebook renders it.

## A. Make a new video (Release 2, one video per chat)

1. Open a **new** chat at claude.ai.
2. Attach these three files from the kit:
   - `AI_BRIEF.md`
   - `docs/TAGS.md`
   - `docs/VIDEO_CARDS.md`
3. Paste this message, changing only the video ID:

> Read AI_BRIEF.md completely and follow it exactly. Write the shot file for video **F2** from its card in VIDEO_CARDS.md. Use only the sets, tags, characters and animations listed in AI_BRIEF.md and TAGS.md. Check the scope of the card (common or plant) and follow section 2 of the brief. Reply with only: the file name, one json block with the complete file, and one line listing any shot you had to substitute.

4. Copy its whole reply.
5. In the Colab notebook, paste the reply between the triple quotes in cell **4b** and run that cell. It:
   - saves the file in the right folder (common or nmp);
   - adds it to the queue;
   - checks it.
6. If cell 4b prints FAIL lines, paste them back into the **same chat**: *"The checker says: ... Give me the corrected complete file."* Paste the new reply into 4b again.
7. Run cell 5 to make the preview. To make only this video, set `ONLY` = `common/F2` in cell 2.

Order to do the Release 2 videos in:
- **Common first, because they serve every plant:** F2, F4, F6, F7, F8, X2, X3, X4, X6, P3.
- **Then NMP:** E1, E2, E3, E4, F9, F10, X5.

## B. Change a video after watching its preview

1. New chat. Attach `AI_BRIEF.md`, `docs/TAGS.md` and the video's current file (for example `kit/videos/common/F5.json` from Drive).
2. Say what to change, by shot number (the first shot is shot 0):

> Read AI_BRIEF.md. Here is F5.json. Change only this: in shot 3 the camera is too close and the label is hidden; move the camera further back and to the left. Increase "version" by 1. Reply with the complete corrected file only.

3. Paste the reply into cell 4b and run it.
4. Run cell 8 (re-make one video) with `VIDEO` = `common/F5`, then cell 5.

## C. Something failed in the notebook

1. Open `MyDrive/HSCR_videos/work/STATE.md`, or run cell 6.
2. New chat. Attach `AI_BRIEF.md` and paste STATE.md:

> Read AI_BRIEF.md, section 8. The notebook failed; here is STATE.md. Tell me exactly what to change.

3. What to do with its answer:
   - **A corrected JSON:** paste it into cell 4b.
   - **An edit to a Python file:** it names the file, the current lines and the replacement lines. Open the file in Drive (`kit/...`) with a text editor, or ask me to make the change. Then Run all: finished work is kept.

## D. Rules that keep the free plan from running out

- One video per chat. Start a new chat for the next video.
- Attach the files; don't paste them as text.
- Don't ask it to "make all the videos" or "write the renderer". The engine is done; only shot files are needed.
- If a chat hits its limit mid-answer, open a new chat and repeat the same message. The work is small enough to fit in one reply.
