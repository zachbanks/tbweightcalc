# tbweightcalc

tbweightcalc turns a lifter's 1RMs into a Tactical Barbell Max Strength
program: the weight, sets, reps and plates for every lift in every week.

## Program

**Template**:
The rules of one Tactical Barbell program: the percentage for each **Week**,
the **Warm-up sets** and the **Working sets**. Max Strength is the only
Template in v1.
_Avoid_: program type, protocol. Do not use "template" for a **Lift preset**.

**Lift preset**:
A named set of **Lifts** that starts a **Block** fast: Classic, Front-Squat
Block, Zercher Block, or Custom. A Lift preset picks lifts only; the
**Template** sets the numbers. A user can add their own Lift presets of 1 to
10 Lifts, built-in or **Custom lifts**, in order.
_Avoid_: template (the old CLI name)

**Block**:
One run of a **Template** for chosen **Lifts** and **1RM entries**, usually
six **Weeks**. A saved Block keeps a snapshot of its output, so a reprint
matches the original.
_Avoid_: cycle, session (the old CLI name), program (for a saved one)

**Block name**:
The title a **Block** is saved with. By default the app makes it from the
naming scheme (the title template in Settings, for example `TB{year}-{n}` gives
TB2026-05); **Custom name** saves a typed name instead. `{n}` is the **Block
number**: 1 + the highest number already used that year.
_Avoid_: title template (that is the setting, not the name)

**Week**:
One week of a **Block**, with a fixed percentage of the 1RM, for example
"WEEK 3 - 90%".

**Current Block**:
The **Block** the Current view shows. Saving a Block makes it the Current
Block; "Make current" on another Block moves it. One per user. With none
marked, the Block with the latest start date stands in.
_Avoid_: active block, today's workout

**Current Week**:
The **Week** of a **Block** the lifter is on: the Week viewed last. Each Block
keeps its own. The lifter moves it by hand; calendar dates do not set it.
_Avoid_: today, session

**Lift**:
An exercise the **Template** knows, for example squat, bench press, deadlift
or weighted pull-up.
_Avoid_: exercise, movement (in UI text)

**Custom lift**:
A **Lift** a user adds: a name and a kind. A barbell Custom lift uses the
**Bar** and plates and the sets of bench press; a bodyweight one is added
weight over bodyweight with the sets of the weighted pull-up. Saved **Blocks**
keep a Custom lift's name and output after it is renamed or deleted. The API
calls it an exercise (`/exercises`).

## Sets

**Working set**:
A set at the **Week**'s percentage of the 1RM. The last Working set line of a
**Lift** is the **Top set**.

**Top set**:
The last set line of a **Lift** in a **Week**: the Working sets the lifter
must complete, for example "(3-5) x 5 - 320 lbs". Shown in bold.

**Warm-up set**:
A lighter set before the **Working sets**, as a share of the working weight.
Barbell lifts only.

**Plate breakdown**:
The plates to load on each side of the **Bar**, heaviest first, for example
"(45 x 3) 2.5".
_Avoid_: plate math, loading

**Bar**:
The bar a **Lift** uses, with a weight and an optional name, for example
"Axle Bar - 25 lbs". The standard Bar is 45 lb.

**Bar option**:
One more **Bar** a **Lift** in a **Block** can be done on, for example an axle
when the gym has one. The Lift keeps one 1RM; the program shows its sets on
each Bar. A bodyweight Lift has no Bar options. Up to 3 per Lift.
_Avoid_: variation, alternate lift, entering the Lift twice

## Inputs and history

**1RM entry**:
A dated one-rep max for one **Lift**: tested, estimated from a set (weight x
reps, Epley), or adjusted from an earlier value. For the weighted pull-up it
holds the added weight and the bodyweight apart. Saving a **Block** adds an entry
per Lift, unless the 1RM is the same as that Lift's latest entry.
_Avoid_: max, PR, training max

**Bodyweight entry**:
A dated bodyweight. The weighted pull-up uses it.

**Session**:
Reserved. The CLI's old "session" (saved lifts) is now a **Block**. Do not
use the word until it gets a new meaning.
