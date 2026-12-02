# Introduction to the build process (challenge)

The original text is in [description.md](description.md). This file gives
the steps as terminal commands.

- Status: solved on 2026-12-02. All 7 checks passed (4 core, 3 stretch).
- Code: `main.go` and `app.rb` are on the branch
  `01_build_systems/02_introduction_to_the_build_process` of
  https://github.com/esauflores/cs406bkk-ai-assisted-devops.
- Page: https://labs.iximiuz.com/challenges/introduction-to-builds-cs406bkk26-ca4c9807
- Difficulty: Easy
- Core checks (4): `verify_main`, `verify_golang`, `verify_build`, `verify_run`
- Stretch checks (3): `verify_stretch_arm64`, `verify_stretch_stripped`,
  `verify_stretch_ruby`. Do one or more of them. Together they give 12 points.
- Code review: not active for this challenge. A direct commit to `main` is
  permitted.

This challenge repeats Part A of
[Understanding Build Fundamentals](../01_understanding_build_fundamentals/README.md).
The source code is different: `handler` also sets the `Content-Type` header.

## Before you start

1. Open the challenge page and click **START SOLVING**.
2. Open the terminal tab in the playground.

## Core tasks

### Step 1: Create main.go in ~/app

```sh
mkdir -p ~/app
cd ~/app
cat > main.go <<'EOF'
package main

import (
    "encoding/json"
    "fmt"
    "log"
    "net/http"
)

type Simple struct {
    Name        string
    Description string
    Url         string
}

func handler(w http.ResponseWriter, r *http.Request) {
    simple := Simple{"Hello", "World", r.Host}

    jsonOutput, _ := json.Marshal(simple)

    w.Header().Set("Content-Type", "application/json")

    fmt.Fprintln(w, string(jsonOutput))
}

func main() {
    fmt.Println("Server started on port 4444")
    http.HandleFunc("/", handler)
    log.Fatal(http.ListenAndServe(":4444", nil))
}
EOF
```

Check `verify_main` turns green.

### Step 2: Make Go available

```sh
export PATH=/usr/local/go/bin:$PATH
go version
```

Expected output: `go version go1.27.3 linux/amd64`. Check `verify_golang`
turns green.

### Step 3: Build

```sh
cd ~/app
go build main.go
ls -l main
```

The build makes the binary `~/app/main`. Check `verify_build` turns green.

Caution: keep the native binary at `~/app/main`. The checks `verify_build`
and `verify_run` look for it. Give each stretch binary its own name.

### Step 4: Run

```sh
cd ~/app
./main &
sleep 1
curl localhost:4444
```

Expected output:

```text
Server started on port 4444
{"Name":"Hello","Description":"World","Url":"localhost:4444"}
```

Look at the headers too:

```sh
curl -si localhost:4444
```

The headers include `Content-Type: application/json`. This comes from the
`w.Header().Set(...)` line. The tutorial version, without this line, sends
`Content-Type: text/plain; charset=utf-8`.

Keep the server running until check `verify_run` turns green. To stop the
server, run `kill %1`.

## Stretch tasks

The checks look for an exact file name in `~/app`. The hint in the
description gives the test that each check does.

| Check | File | Test |
|---|---|---|
| `verify_stretch_arm64` | `~/app/main-arm64` | `file ./main-arm64 \| grep -q aarch64` |
| `verify_stretch_stripped` | `~/app/main-stripped` | `file ./main-stripped \| grep -q 'stripped$'` |
| `verify_stretch_ruby` | `~/app/app.rb` | `grep -q sinatra ~/app/app.rb` |

### Stretch A: Cross-compile for ARM64

```sh
cd ~/app
GOOS=linux GOARCH=arm64 go build -o main-arm64 main.go
file ./main ./main-arm64
```

Output (shortened):

```text
./main:       ELF 64-bit LSB executable, x86-64, ... dynamically linked ... not stripped
./main-arm64: ELF 64-bit LSB executable, ARM aarch64, ... statically linked ... not stripped
```

Compare the two lines of output. Questions:

- What changed?
- What did not change?

### Stretch B: Strip the binary

```sh
cd ~/app
go build -ldflags='-s -w' -o main-stripped main.go
file ./main-stripped
du -b ./main ./main-stripped
```

Output (shortened):

```text
./main-stripped: ELF 64-bit LSB executable, x86-64, ... dynamically linked ... stripped
9789554 ./main
6643975 ./main-stripped
```

The stripped binary is about 32% smaller.

Questions:

- Why is the size difference what it is?
- What did you lose when you removed the symbol table and debug data?

### Stretch C: Write the app in Ruby

Create the file:

```sh
cd ~/app
cat > app.rb <<'EOF'
#!/usr/bin/env ruby
require 'sinatra'
require 'json'

set :port, 4444
set :bind, '0.0.0.0'
set :environment, 'development'

get '/' do
  content_type :json

  { Name: 'Hello',
    Description: 'World',
    Url: request.host_with_port }.to_json
end
EOF
```

The keys and the `Url` value make the same JSON as the Go app.

Install Ruby and the gems:

```sh
sudo apt-get update && \
  sudo apt install -y ruby ruby-dev && \
  sudo gem install --no-document sinatra json rackup
```

Caution: do not type the next command while `apt` runs. The terminal can
lose text that you type while a command runs.

Caution: the Go server also uses port 4444. Stop it before you start the
Ruby server:

```sh
kill %1
chmod +x app.rb
./app.rb
```

Question: what must you install to run the Go binary, and what must you
install to run the Ruby script?

## GitHub repository

The course uses one repository for all the work. Create it now:

1. Create a repository on GitHub, for example
   `harbour-space-cs406bkk26-devops`.
2. Commit `main.go` to the `main` branch and push it.

From the next challenge, use a branch and a pull request for each challenge.
See "Submission workflow" in [description.md](description.md).
