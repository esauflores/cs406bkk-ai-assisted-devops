# Understanding Build Fundamentals (tutorial)

The original text is in [description.md](description.md). This file gives
the same steps as terminal commands.

- Status: completed on 2026-12-02. Tested from a clean playground. Part A: all 3 checks
  passed. Part B: all steps work (it has no checks).
- Page: https://labs.iximiuz.com/tutorials/introduction-to-build-pipelines-cs406bkk26-1927ae7c
- Checks: 3 (create `main.go`, make Go 1.27.3 available, build succeeds)

This tutorial compares two workflows:

- A compiled language (Go). A build step makes a binary. The binary is the
  artifact.
- An interpreted language (Ruby). There is no build step. The source code is
  the artifact.

## Part A: Build a Go application

### Step 1: Create the source file

The tutorial uses the **IDE** tab to create the `app` folder and `main.go`.
You can also use the terminal. Create the folder and the file:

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

    fmt.Fprintln(w, string(jsonOutput))
}

func main() {
    fmt.Println("Server started on port 4444")
    http.HandleFunc("/", handler)
    log.Fatal(http.ListenAndServe(":4444", nil))
}
EOF
```

Check 1 (`verify_main`, "Waiting for the main.go to be created...") turns
green. Check 2 (`verify_golang`) also turns green now. It looks for Go in
`/usr/local/go`, not in your `PATH`.

### Step 2: Try to build

```sh
go build -o main main.go
```

The build fails:

```text
-bash: go: command not found
```

This failure is expected. The Go compiler is on the machine, at
`/usr/local/go`, but its folder is not in your `PATH`. To see this, run
`command -v go`. It prints nothing.

### Step 3: Add Go to your PATH

```sh
export PATH=/usr/local/go/bin:$PATH
go version
```

Expected output:

```text
go version go1.27.3 linux/amd64
```

Note: `export` changes only the current shell. A new terminal tab does not
have this change. To keep it, add the `export` line to `~/.bashrc`.

### Step 4: Build again

```sh
go build -o main main.go
ls -l main
```

The build succeeds and makes the file `main` (about 9.8 MB). Check 3
(`verify_build`, "Waiting for the build to succeed...") turns green.

### Step 5: Run the application

Start the server in the background, then send a request to it:

```sh
./main &
curl localhost:4444
```

Expected output:

```text
Server started on port 4444
{"Name":"Hello","Description":"World","Url":"localhost:4444"}
```

You can also open the **App** tab to see the same JSON.

To stop the server, run `kill %1`, or run `./main` without `&` and push
`Ctrl+C`.

### Step 6: Look at the binary

```sh
file ./main
```

Output:

```text
./main: ELF 64-bit LSB executable, x86-64, version 1 (SYSV), dynamically
linked, interpreter /lib64/ld-linux-x86-64.so.2, Go BuildID=..., with
debug_info, not stripped
```

What the fields mean:

- **ELF 64-bit LSB executable, x86-64**: a Linux program for 64-bit Intel
  and AMD CPUs.
- **dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2**: the
  program loads some system libraries (libc) when it starts. The `net`
  package causes this. To make a static binary, build with
  `CGO_ENABLED=0 go build -o main main.go`.
- **with debug_info, not stripped**: the file keeps its symbol and debug
  data. A stripped binary is smaller, but it is harder to debug. To strip
  it, build with `go build -ldflags="-s -w" -o main main.go`.

The binary is the artifact. You can copy only this file to another Linux
machine with the same CPU type, and it runs. That machine does not need Go
or the source code.

## Part B: Run the same application in Ruby

This part has no checks.

### Step 1: Create the source file

```sh
cd ~/app
cat > app.rb <<'EOF'
require 'sinatra'
require 'json'

set :port, 4444
set :bind, '0.0.0.0'
set :environment, 'development'

get '/' do
  content_type :json

  { name: 'Hello',
    description: 'World',
    Url: request.url }.to_json
end
EOF
```

### Step 2: Install Ruby and the libraries

The three commands are in one `&&` chain. Each command starts only after
the one before it ends without an error. This takes about 1 to 2 minutes.

```sh
sudo apt-get update && \
  sudo apt install -y ruby ruby-dev && \
  sudo gem install --no-document sinatra json rackup
```

At the end, `gem` prints a line like `9 gems installed`.

Caution: do not type the next command while `apt` runs. The terminal can
lose text that you type while a command runs.

### Step 3: Run the application

Caution: the Go server also uses port 4444. Stop it before you start the
Ruby server:

```sh
kill %1
```

Then start the Ruby server:

```sh
ruby app.rb
```

The server runs in the foreground. It prints log lines from WEBrick and
Sinatra, with the port 4444.

From a second terminal, run `curl localhost:4444`. The response shows
the local URL:

```text
{"name":"Hello","description":"World","Url":"http://localhost:4444/"}
```

The **App** tab shows the playground's public URL in the `Url` field.

This JSON is different from the Go app in two ways:

- The keys `name` and `description` are in lowercase. The Go app sends
  `Name` and `Description`, because Go uses the names of the struct fields.
- `Url` is the full URL of the request. The Go app sends only the host
  (`r.Host`). The Ruby app sends `request.url`. The App tab goes through the
  public URL of the playground, so that URL shows.

To stop the server, push `Ctrl+C`.

### Step 4: Run the script without the `ruby` command

Add a shebang line at the top of `app.rb`:

```sh
sed -i '1i #!/usr/bin/env ruby' app.rb
head -1 app.rb
```

Expected output:

```text
#!/usr/bin/env ruby
```

Make the file executable and run it:

```sh
chmod +x app.rb
./app.rb
```

The server starts on port 4444, as in step 3. The **App** tab shows the same
JSON. To stop the server, push `Ctrl+C`.

The shebang tells Linux which interpreter runs the file. `/usr/bin/env ruby`
finds `ruby` in your `PATH`. This is better than `/usr/bin/ruby`, because
Ruby is not always in `/usr/bin`.

## Summary

| | Go | Ruby |
|---|---|---|
| Build step | Yes (`go build`) | No |
| Artifact | The binary `main` | The source file `app.rb` |
| Needed on the target machine | Only the binary (and libc, if it is dynamically linked) | Ruby, plus the gems `sinatra`, `json` and `rackup` |
| Run command | `./main` | `ruby app.rb` or `./app.rb` |

## Questions for your agent

- Why does `go build` make a program that runs without Go, when
  `ruby app.rb` needs Ruby?
- What does "statically linked" mean? When is it better than "dynamically
  linked"?
- Why is `#!/usr/bin/env ruby` better than `#!/usr/bin/ruby`?
- What is the operational difference between a deploy of a compiled
  language and a deploy of an interpreted language?
