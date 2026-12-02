---
name: iximiuz-lab
description: Work on the iximiuz Labs training "AI Assisted DevOps 2026 // CS406BKK". Use to add a tutorial or challenge to this project, to start or drive its lab playground, or to call the iximiuz Labs API.
---

# iximiuz Labs: the CS406BKK training

The training page: https://labs.iximiuz.com/trainings/ai-assisted-devops-2026-cs406bkk-c0563494/program

Drive the site with `misu-ai-browser` (Brave on Misu, signed in to the
user's account). Read the `misu-ai-browser` skill for its commands. When a
page shows "JOIN TRAINING" or a sign-in form, the session has expired: ask
the user to sign in in that Brave window.

## Add an item to this project

An item is one tutorial or challenge of the training program. Do these steps
in order. Each step ends at its **done** line.

1. **Find the item.** Get the unit list from the API (see "API" below).
   Each unit has `title`, and `tutorials` and `challenges` as slug maps.
   The program page gives the order of items in a unit.
   Done: you have the unit, the item title, its kind and its page URL.
2. **Make the folder.** Use `NN_<unit_title>/NN_<item_title>/`, in
   snake_case. Use the unit number in the program and the item number in
   the unit, for example `01_build_systems/02_introduction_to_the_build_process/`.
   Done: the folder exists.
3. **Save the description.** Open the item page, but do not start it. Run:

   ```sh
   misu-ai-browser goto PAGE_URL
   misu-ai-browser eval --file=.agent/skills/iximiuz-lab/scripts/extract-description.js \
     | uv run -q .agent/skills/iximiuz-lab/scripts/html2md.py > FOLDER/description.md
   ```

   Done: `description.md` starts with `# <title>`, has each check as a
   `**Check** \`name\`` line, and has no "How to Author" footer.
4. **Read the description.** Read all of `description.md`, including every
   hint and every stretch task. Get the list of checks from the API
   (`tasks` in the item). Done: you can name each check and the step that
   turns it green.
5. **Plan and write the README.** You plan the steps; the runner (step 7)
   only runs them. Write `FOLDER/README.md` from the description only. Use
   the form of `01_build_systems/01_understanding_build_fundamentals/README.md`:
   - a header list: status, page URL, the checks;
   - one `### Step N` for each action, with one `sh` block of commands,
     the expected output and the check that turns green. The runner reads
     the `sh` blocks in order, so put each command a reader must run in a
     `sh` block, and put output in `text` blocks;
   - `cd FOLDER` at the start of each step that works in a folder, so the
     step runs in any shell;
   - a long command (`apt`, `gem install`, a download) and the commands
     after it in one `&&` chain, with `\` at the end of each line. The
     terminal loses text typed while a command runs;
   - for a server that runs in the foreground: what the **App** tab shows,
     and "To stop the server, push `Ctrl+C`";
   - files made with a quoted heredoc (`cat > FILE <<'EOF'`), with the file
     text exactly as in the description;
   - the questions of the item, as a list.

   Write in ASD-STE100 Simplified Technical English, at about 80%.
   Set the status to "not tested yet". Done: each check of step 4 has a
   step in the README.
6. **Update the index.** Add the item to the table in the root `README.md`.
7. **Test it, when the user asks.** A Haiku subagent (the runner) runs the
   commands; you keep the plan and the README.
   1. Start the lab and run `term.py open` (see "Drive the lab"). Get the
      play ID from the API, and the lab tab ID from `misu-ai-browser tabs`.
   2. Split the README:
      `python3 .agent/skills/iximiuz-lab/scripts/blocks.py FOLDER/README.md BLOCK_DIR`.
   3. Fill in [`runner.md`](runner.md) with
      `scripts/brief.py` (see its `--help` lines) and start the runner with
      the Agent tool, `model: haiku`. Give it one part of the README at a
      time (for example Part A), so each report stays short.
   4. Read the report. For each `different` or `error` line, find the cause
      and correct the README. When the cause is not clear, run the block
      yourself with `term.py`.
   5. Repeat 3 and 4 for each part.
   6. Bring the lab page back: run `term.py close`. It closes the terminal
      tab and puts the lab page in front, so the user sees it.
   7. Verify that the item is done:
      `misu-ai-browser eval --file=.agent/skills/iximiuz-lab/scripts/verify-done.js`.
      It gives `done: true` when every check has status 40, the header
      shows **Tasks N/N**, and the item is ready:
      - a tutorial shows the **COMPLETE** button. Tell the user the counter
        and the check names, and that **COMPLETE** is in front of them to
        click. The user clicks it, not you.
      - a challenge gets the status `solved` by itself. It has no
        **COMPLETE** button. Tell the user the counter and the check names.

   Done: the lab page is in front, `verify-done.js` gives `done: true`, the
   user knows, every block is `ok`, and the README status gives the date,
   the check count and the parts tested.

## Drive the lab

- **Start**: click **START TUTORIAL** or **START SOLVING** on the item page.
  This creates a playground ("play"). It runs for 2 hours at most. All
  units use the playground `custom-jenkins-l-127630f8` (one machine,
  `jenkins`, user `laborant`).
- **Terminal**: use `scripts/term.py` (read its docstring). On the lab
  page, click the terminal tab (named `developer` in tutorials) so its
  iframe signs in, then run `term.py open`. It opens that terminal as its
  own Brave tab, where a script can paste and read text. Then:
  `term.py run BLOCK_FILE` pastes a whole block in one paste and checks
  each heredoc file with `md5sum`; `term.py wait` prints the screen when
  the prompt comes back.
- **Why not type**: `misu-ai-browser type` loses lines when it types fast
  into the web terminal, and drops text that has newlines. One paste keeps
  every line.
- **Shell state**: the `term.py` tab is a new shell. It does not have the
  `cd` or `export` of other terminal tabs. Start each README step that needs
  a folder with `cd`.
- **See the checks**: the **Tasks N/M** counter in the page header, or
  `GET /plays/{id}/tasks`.
- **Finish**: run `term.py close` to put the lab page in front. When all
  checks of a tutorial are green, a **COMPLETE** button appears: leave it
  for the user to click. It changes the user's record. A challenge has no
  such button: it becomes `solved` when its checks pass.

## Jenkins

The course makes Jenkins jobs by hand in the web UI (Freestyle jobs, no
Jenkinsfile), until an item says otherwise. Do the UI steps of the README
yourself with `misu-ai-browser`. The Haiku runner does only terminal
blocks.

- **Open**: on the lab page, click the **Jenkins** tab, so its iframe signs
  in. Then open the iframe URL (without the `.auth/login?token=...` part)
  as its own Brave tab with `misu-ai-browser open URL`. Use `--tab=ID` on
  every command for that tab.
- **Sign in**: user `admin`, password `admin` (set by JCasC in the
  playground).
- **Job workspace**: `/var/lib/jenkins/jobs/JOB/workspace`, for Freestyle
  and Pipeline jobs, because `jenkins.yaml` sets `workspaceDir` to
  `${ITEM_ROOTDIR}/workspace`. The descriptions say
  `/var/lib/jenkins/workspace/JOB`, and some checks read files there (for
  example `verify_test_stage` in 01_05). When a check fails but the build
  is correct, link the path as the `jenkins` user:
  `sudo -u jenkins mkdir -p /var/lib/jenkins/workspace && sudo -u jenkins
  ln -sfn /var/lib/jenkins/jobs/JOB/workspace /var/lib/jenkins/workspace/JOB`.
  Use `sudo -u jenkins` to read or change Jenkins files.
- **Repository and branch**: the job clones
  `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git` with the
  branch specifier `*/<item branch>` (not `*/main`; `main` has no code).
  Push the item branch before the first build.
- **UI controls**:
  - The SCM radio buttons do not show in the snapshot. Click
    `label[for="radio-block-1"]` for **Git**.
  - Two inputs are named `_.name`; the visible one is the branch
    specifier.
  - The **Execute shell** box is a CodeMirror editor: click `.CodeMirror`,
    then `misu-ai-browser type`. Check it with
    `document.querySelector(".CodeMirror").CodeMirror.getValue()`.
  - With `goto`, give the full URL; a path alone goes to `/`.
  - After `goto`, take a snapshot before you fill a field: a fill sent
    before the page is ready is lost.
  - **New Item** types (Freestyle project, Pipeline, Multibranch Pipeline)
    are hidden radio inputs: click the type by its text
    (`text:Multibranch Pipeline`), check that the radio is checked, then
    click `#ok-button`.
  - A Pipeline job: **Definition** and **SCM** are `select` controls
    (`Pipeline script from SCM`, `Git`); **Script Path** stays
    `Jenkinsfile`.
- **Multibranch jobs** encode `/` in a branch name as `%2F` in the sub-job
  name; in a URL it becomes `%252F`.
- **Build results**: read them with the Jenkins JSON API from the Jenkins
  tab, for example
  `fetch("/job/JOB/lastBuild/api/json?tree=number,result,building")` and
  `fetch("/job/JOB/lastBuild/consoleText")`.
- **At the end**: close the Jenkins tab with `misu-ai-browser close-tab
  --tab=ID`, then run `term.py close`.

## GitHub repository

The course uses one public repository for all its work, with one branch for
each item.

- Repository: https://github.com/esauflores/cs406bkk-ai-assisted-devops
  (public). Its `main` is this project: the notes and this skill.
- Two kinds of branch:
  - `main`: this project (the notes and this skill). No app code.
  - One branch for each item, named as the item folder path, for example
    `01_build_systems/03_your_first_build_pipeline`. It holds, at the
    root, the app code that the item made in the lab (`main.go`,
    `app.rb`, ...) and a copy of the item README as `README.md`. It has no
    notes folders. Jenkins jobs clone it and build at the root.
- Each item branch starts from the branch of the item before it, so the
  code grows from item to item. The first item branch is an orphan branch
  (no notes history).
- Two folders, so that nobody switches branches:
  - `~/Projects/ai-assisted-devops-2026`: always on `main`.
  - `~/Projects/ai-assisted-devops-2026-work`: a git worktree of the same
    repository, on the branch of the current item.
- To start an item, in the work folder:
  `git switch -c NEW_BRANCH` (from the branch of the item before it).
- When the item is done (step 7), in the work folder: copy the code that
  the item made in the lab to the root (with the text from its README),
  copy the item README to `README.md`,
  check that it builds (`go` is installed with mise), commit, and push the
  branch.
- Notes go to `main` in the main folder: commit, then push.
- Commits: code changes on the item branch, commit and push directly.
  For notes on `main`, show the user the list of proposed commits (branch,
  message, files), with one topic in each commit, then apply them. Also update the root `README.md` index (status and branch link)
  and the status line of each changed item README, on `main` and on the
  item branch.
- In the main folder, branch names are also folder names: use
  `refs/heads/BRANCH` or `--` in git commands.
- Open a pull request or merge into `main` only when the user asks.
- When an item asks for a new repository, propose a name to the user and
  wait for their OK. Then create it with `gh repo create NAME --public`.

## API

Base URL: `https://labs.iximiuz.com/api`. It returns JSON.

**Auth**: in the browser, the session cookie is HttpOnly, so call the API
with `fetch` inside the page:

```sh
misu-ai-browser eval 'JSON.stringify(await (await fetch("/api/auth/me")).json())'
```

Outside the browser, use the `labctl` credentials (`labctl auth login`).
Send `Authorization: Basic base64(sessionId:accessToken)`.

| Call | Gives |
|---|---|
| `GET /auth/me` | The user, the tier, `isInstructor` |
| `GET /trainings/ai-assisted-devops-2026-cs406bkk-c0563494` | The training: `units[]` (with `tutorials` and `challenges` slug maps), `challenges[]`, `tutorials[]`, `student.status` |
| `GET /tutorials/{name}`, `GET /challenges/{name}` | One item: `title`, `description`, `playground`, `status` (`todo`, `attempted`, ...), `tasks` (the checks, with `needs`), and `play` when a lab runs |
| `GET /plays` | The user's playgrounds. A running one has `destroyed: false` and state `RUNNING` |
| `GET /plays/{id}/tasks` | The check results of a running play. `status: 40` means the check passed |

In unit maps, slugs use `_`. In URLs and API paths, slugs use `-`.

The API does not give the description text. `/content/markdown` and
`/content/files` are for authors only (400 or 403). This is why step 3 reads
the rendered page.

Calls that change state (start, stop, complete) use
`PATCH /challenges/{name}`, `PATCH /tutorials/{name}`, and `POST /plays`.
Use the page buttons instead, so that the user can see the change. For the
request bodies, see `api/*.go` in https://github.com/iximiuz/labctl.
