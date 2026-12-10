# What the finishing run needs (T-261208-15)

## HI: waiting
- **hi voice recording** → save as `hi/audio.mp3` (paste voice_script.txt into ElevenLabs and save the result with this name)

## EN: waiting
- **en voice recording** → save as `en/audio.mp3` (paste voice_script.txt into ElevenLabs and save the result with this name)

## Gemini prompts for new puppet sheets

### queen → save as `assets/puppets/sheet-queen.png`

Paper puppet of an English queen of 1600 in a red-and-gold gown with a stiff white ruff collar and a small gold crown. Character design sheet for a paper puppet (cut-out paper doll) that will be animated with code. Match the attached reference sheet exactly in style: flat-coloured paper cut-out pieces with slightly rough hand-cut edges, subtle paper texture, brass split-pin rivets at every joint, oversized round head and tiny body, every piece separated with clear gaps on a pure flat chroma-green background (#00B140). It personifies a side, it is not a portrait of any real person. Pieces: head, torso, left upper arm, left forearm with hand, right upper arm, right forearm with hand, left leg with shoe, right leg with shoe, the hat/crown as its own piece, a rolled scroll tied with a ribbon as its own piece; plus three extra head variants (calm, worried, smug). A small brass split-pin dot marks each joint position on each piece. No text, no labels, no cast shadows on the green background, nothing overlapping.

Add the sheet to `assets/puppets/sheets.json`, then ask Claude to add its rig.

### merchant → save as `assets/puppets/sheet-merchant.png`

Paper puppet of an English London merchant of 1600 in a dark doublet, white collar and a tall dark hat, a purse at the belt. Character design sheet for a paper puppet (cut-out paper doll) that will be animated with code. Match the attached reference sheet exactly in style: flat-coloured paper cut-out pieces with slightly rough hand-cut edges, subtle paper texture, brass split-pin rivets at every joint, oversized round head and tiny body, every piece separated with clear gaps on a pure flat chroma-green background (#00B140). It personifies a side, it is not a portrait of any real person. Pieces: head, torso, left upper arm, left forearm with hand, right upper arm, right forearm with hand, left leg with shoe, right leg with shoe, the hat/crown as its own piece, a rolled scroll and a small coin purse as its own piece; plus three extra head variants (calm, worried, smug). A small brass split-pin dot marks each joint position on each piece. No text, no labels, no cast shadows on the green background, nothing overlapping.

Add the sheet to `assets/puppets/sheets.json`, then ask Claude to add its rig.

### cgov → save as `assets/puppets/sheet-cgov.png`

Paper puppet of a stern Company governor of the 1700s in a red coat with gold buttons, white wig and a black tricorne hat. Character design sheet for a paper puppet (cut-out paper doll) that will be animated with code. Match the attached reference sheet exactly in style: flat-coloured paper cut-out pieces with slightly rough hand-cut edges, subtle paper texture, brass split-pin rivets at every joint, oversized round head and tiny body, every piece separated with clear gaps on a pure flat chroma-green background (#00B140). It personifies a side, it is not a portrait of any real person. Pieces: head, torso, left upper arm, left forearm with hand, right upper arm, right forearm with hand, left leg with shoe, right leg with shoe, the hat/crown as its own piece, a ledger book as its own piece; plus three extra head variants (calm, worried, smug). A small brass split-pin dot marks each joint position on each piece. No text, no labels, no cast shadows on the green background, nothing overlapping.

Add the sheet to `assets/puppets/sheets.json`, then ask Claude to add its rig.

Prompts for the existing sheets are in `prompts/comic/GEMINI_PROMPTS.md`.

