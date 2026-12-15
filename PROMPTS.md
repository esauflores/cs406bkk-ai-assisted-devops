# PROMPTS: Build and Deploy Artifact

## Questions I asked the agent

- "The challenge says the JSON shape is `"Name":"Hello"` and
  `"Description":"World"`. My application answers `"esauflores"` in the
  description. Does the check read the description?" — Answer: the item
  text names both fields, so the application must give both. I changed
  one line in `main.go` and left the test alone; the test checks `Url`.
- "Which copy command keeps the key out of the repository?" — Answer:
  `scp` with `withCredentials`, the `target-ssh` credential of the
  playground, and no key file in the branch.

## Decisions

- **Three deploy stages, not one.** `Deploy` copies the files, `Start`
  enables and restarts the unit, `Verify` polls the application. A failed
  copy stops the pipeline before the restart.
- **The unit is `myapp.service`.** The optional auto-check reads that
  name. `User=laborant` and `Restart=on-failure` are in the file.
- **The deploy runs again without cleanup.** Each SSH call is one action:
  stop the unit, make the folder, copy the binary, copy the unit,
  `daemon-reload`, `enable`, `restart`. A second run finds the services
  and replaces them. `restart` starts the new binary: `start` would leave
  the old process in memory.
- **A green build means serving traffic.** The `Verify` stage calls the
  application 10 times, 2 seconds apart, and fails after that. A copied
  binary alone would not pass.

## What I pushed back on

- The agent first proposed `scp` of a private key to `target`. The
  playground already authorizes the public key, so a second key adds a
  secret and no value.
- The agent proposed a `User=myapp` account with a new system user. The
  check accepts any non-root user, and `laborant` already owns the
  folder. A new user adds a step and no score.