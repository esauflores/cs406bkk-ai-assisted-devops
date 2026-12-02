<!-- Source: https://labs.iximiuz.com/tutorials/introduction-to-build-pipelines-cs406bkk26-1927ae7c -->

# Understanding Build Fundamentals

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Linux](https://labs.iximiuz.com/tutorials?category=linux)[CI/CD](https://labs.iximiuz.com/tutorials?category=ci-cd)

This tutorial explores the core concepts behind the Jenkins build process. You'll learn about build jobs, pipelines, and automation workflows that form the foundation of continuous integration. By the end of this guide, you'll have a solid understanding of how Jenkins orchestrates the building, testing, and deployment of software applications.

> **How to watch this tutorial:** you're welcome to code along, or just watch — both work. The split-attention effect is real: trying to type while deeply following the narrative is the worst mode. Pick one. This URL is here for you to replay at home when you solve the challenge.

## Developer Workflow Tutorial

In this guide, we'll explore the typical activities developers perform when building applications. We'll examine two different approaches:

1. Working with a compiled language
2. Working with an interpreted language

Each workflow has its own unique steps and considerations that are essential to understand when developing software.

## Building a Go application

1. Open IDE tab and create folder `app`.
2. Create `main.go` with the following contents.

```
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
```

**Check** `verify_main`: Waiting for the main.go to be created...

3. Switch to developer tab, run the build command and observe, what happens

```
cd app
go build -o main main.go
```

> **✓ Checkpoint** — you have created `main.go` and tried to build it. Record what happened. If the shell cannot find `go`, check `command -v go` and your `PATH`. The compiler is already installed at `/usr/local/go`; the next step makes it available to this shell. If your build succeeded, identify which compiler ran rather than trying to manufacture a failure.
> If you fell behind, wait for the next checkpoint and just watch.

## Make the Go compiler available to your shell

```
export PATH=/usr/local/go/bin:$PATH
go version
```

**Check** `verify_golang`: Checking that Go 1.27.3 is available...

Now build the command should succeed!

```
go build -o main main.go
```

**Check** `verify_build`: Waiting for the build to succeed...

## Run the application

```
./main
```

And open the App tab to check output of the application.

Another way to verify the output is the command `curl localhost:4444`

> **✓ Checkpoint** — you have a running Go server on port 4444 and can see its JSON output. You have a **binary** (the file `main`) that exists independently of the source code. You could copy just this binary to another machine without any Go source, and it would still run — this is what "an artifact" means.

> **Ask the agent:** paste the output of `file ./main` to your coding agent and ask it to explain each field — what "ELF 64-bit LSB executable" means, what "statically linked" or "dynamically linked" implies operationally, and what "stripped" vs "not stripped" would change.  
> Once you understand the answer, come back and ask a follow-up: *"If I only have this binary (no source, no Go compiler), what do I need on the target machine to run it?"*

## Building and running a Ruby application

Now, let's explore the same application, but written in dynamic language.

create app.rb file

```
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
```

Install ruby interpreter and dependencies

```
sudo apt-get update
sudo apt install -y ruby ruby-dev
sudo gem install --no-document sinatra json rackup
```

Run the application with the interpeter

```
ruby app.rb
```

### Trick with shebang

You can omit interpreter for application by adding a so called shebang string to the top of the file

add to the top of app.rb

```
#!/usr/bin/env ruby
```

and set executable attribute to the script

```
chmod +x app.rb
./app.rb
```

> **Hint: What happens under the hood?**
>
> System checks the executable attribute, if it's set it tries to find interpreter at the first row, after #! symbols. If found, the rest goes to stdin. Same as you would run
>
> ```
> cat app.rb | ruby
> ```
>
> It's generally better to use `#!/usr/bin/env ruby` instead of `#!/usr/bin/ruby`
>
> The first variant uses PATH variable to find where ruby interpreter is located, while in the second variant it's hardcoded.

Try to change something in both applications and re-run.

> **Hint: What was different in the process?**
>
> There is no build step for interpreted language. With ruby you can just re-run your application, but with Go you need to rebuild.

> **✓ Checkpoint** — you have both a Go binary and a Ruby script running. You've seen the operational contrast: Go requires a build to produce an artifact (the binary), Ruby treats source as the artifact directly. If the two tabs showed the same JSON response, the two applications are functionally identical but operationally very different.

> **Ask the agent:** *"I have two small web apps — one written in Go that compiles to a static binary, and one written in Ruby that runs directly from source via `ruby app.rb` or `./app.rb` with a shebang. I need to deploy them to a fresh VM. What's the minimum set of things I need to install on the target machine for each? What are the size and startup-time implications of each approach? Which would you expect to be more reproducible across different Linux distros, and why?"*  
> Compare the agent's answer to what you saw in this tutorial. Are there specific cases the agent missed?

## Deepen your understanding

Ask your agent to explain one concept from this tutorial you're least sure about. Then, in 2–3 sentences, explain it in your own words — keep this as a personal learning note and bring unresolved questions to class.

Candidates for a good "Deepen" prompt from today's material:

- Why does `go build` produce something that runs without Go installed, but `ruby app.rb` requires Ruby?
- What does "statically linked" mean and when is it a good choice vs dynamically linked?
- Why is `#!/usr/bin/env ruby` preferred over `#!/usr/bin/ruby` even though both usually work?
- What's the operational difference between a compiled-language deploy and an interpreted-language deploy?
