# AI Assisted DevOps 2026 (CS406BKK)

Step-by-step notes for the tutorials and challenges of the iximiuz Labs
training.

- Training program: https://labs.iximiuz.com/trainings/ai-assisted-devops-2026-cs406bkk-c0563494/program
- Dates: 2026-11-29 to 2026-12-18
- Playground for all units: `custom-jenkins-l-127630f8` (one machine, `jenkins`)

## Layout

Each unit has a folder. Each tutorial or challenge has a subfolder in its
unit folder, with two files:

- `description.md`: the text of the item page, as Markdown. Each automatic
  check shows as a **Check** line.
- `README.md`: the steps as terminal commands, written from the description.

The skill [`.agent/skills/iximiuz-lab`](.agent/skills/iximiuz-lab/SKILL.md)
tells an agent how to add an item, how to drive the lab, and how to use the
iximiuz Labs API.

## How to use the notes

1. Open the item page and click **START TUTORIAL** or **START SOLVING**.
2. Open the terminal tab of the playground.
3. Copy each command block of the README into the terminal, in the given
   order.
4. Look at the **Tasks** counter in the page header. Each check turns green
   when you do its step.
5. When all checks pass, click **COMPLETE**.

The playground stops after 2 hours. To get more time, hover over the timer
in the page header.

### How to create a file in the terminal

Use a heredoc. The shell writes all the lines between the two `EOF` markers
into the file:

```sh
cat > hello.txt <<'EOF'
first line
second line
EOF
```

Keep the quotes around `'EOF'`. They stop the shell from changing `$`,
backticks and `\` in the file text.

You can also use the **IDE** tab. It is a code editor for the same machine.

## Contents

| Unit | Item | Type | Status |
|---|---|---|---|
| 01 Build Systems | [01 Understanding Build Fundamentals](01_build_systems/01_understanding_build_fundamentals/README.md) | Tutorial | Tested from a clean start (3/3 checks, Part A and B) |
| 01 Build Systems | [02 Introduction to the build process](01_build_systems/02_introduction_to_the_build_process/README.md) | Challenge | Solved (7/7 checks); main.go pushed to the course repository |
| 01 Build Systems | [03 Your First Build Pipeline](01_build_systems/03_your_first_build_pipeline/README.md) | Tutorial | Tested (1/1 check, CI loop works) |
| 01 Build Systems | 04 Build Pipeline As a Code | Tutorial | To do |
| 01 Build Systems | 05 Unit Testing | Tutorial | To do |
