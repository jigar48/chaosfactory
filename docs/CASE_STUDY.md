# Case study: one plan, two renderers

**Problem.** AI video tools give you a new character every time and no control over a pause. Hand animation gives control but costs days per joke. We wanted recurring characters, exact timing and a new episode every day.

**Idea.** Separate what happens from how it looks. A storyboard says who does what and when. A compiler turns it into a RenderPlan: the position of every bone, prop and camera on every frame. Everything after that only applies numbers.

**What that bought us**

- The browser preview and the Blender render cannot disagree about motion. One module makes it for both.
- Motion is tested without opening Blender. Every action is compiled for every body type it claims to support.
- A crashed render resumes at the frame where it stopped, and still poses are rendered once.
- Users and AI models can only supply data. There is no code path from a prompt to an executable script.

**What went wrong**

- The first vertical episodes had tiny characters in tall empty rooms. We changed the master to 4:5.
- Early jokes ended on the action. They got better when the last beat became a face.
- The built-in writer ignored objects people typed. Now a kettle in the prompt is a kettle in the scene.
- A video export crashed for every social preset until a test ran the real renderer instead of a stand-in.

**What we do not know yet.** Whether people laugh. The critic scores craft, not laughter, and no audience has voted. That is the next thing to measure.
