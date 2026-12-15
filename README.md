# Introduction to Observability (tutorial)

- Status: live validation passed on 2026-12-15. The counter app answered on
  `target:4444`, Prometheus read it as `UP`, and the Grafana panel showed
  the counter at 11 after 10 calls. Check `setup_target_go` is green.
- [Lab page](https://labs.iximiuz.com/tutorials/monitoring-with-grafana-prometheus-cs406bkk26-f1863adb)
- Check: `setup_target_go`. The playground runs it at start, on the machine
  `target`. It verifies Go 1.27.3.

The item text is in [description.md](description.md). The playground is
`custom-jenkins-l-127630f8`. It has the machines `jenkins`, `target`,
`docker` and `kubernetes`.

The tutorial puts the application on `target` and the stack (Grafana and
Prometheus) in containers on `docker`. Prometheus reads the metrics of the
application across the playground network.

This branch holds a new application: the counter app of this tutorial. It
replaces the Go application of the earlier items at the branch root.

## The way to follow

| Step | Where | What |
|---|---|---|
| 1 | workstation | Write `main.go`, `compose.yaml` and `config/prometheus.yaml`. |
| 2 | workstation | Commit and push the branch. |
| 3 | lab page | Click **START TUTORIAL**. |
| 4 | target | Build the application. |
| 5 | target | Start the application and call it. |
| 6 | docker | Start Grafana and Prometheus. |
| 7 | lab page | Open the tabs **Grafana** and **Prometheus**. |
| 8 | Grafana | Add Prometheus as a data source. |
| 9 | Prometheus | See the target `myapp` as `UP`. |
| 10 | Grafana | Make a dashboard panel and call the application. |

## Preparation on the workstation

### Step 1. Write the application and the stack

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > main.go <<'EOF'
package main

import (
    "encoding/json"
    "fmt"
    "net/http"

    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promauto"
    "github.com/prometheus/client_golang/prometheus/promhttp"
)

var counter = promauto.NewCounter(prometheus.CounterOpts{
    Name: "api_calls_total",
    Help: "The total number of processed API calls",
})

func handler(w http.ResponseWriter, r *http.Request) {
    if r.URL.Path == "/" {
        counter.Inc()
    }

    jsonOutput, _ := json.Marshal(map[string]string{"hello": "world"})
    fmt.Fprintln(w, string(jsonOutput))
}

func main() {
    http.HandleFunc("/", handler)
    http.Handle("/metrics", promhttp.Handler())

    fmt.Println("Server :4444")
    http.ListenAndServe(":4444", nil)
}
EOF
cat > compose.yaml <<'EOF'
services:
  grafana:
    image: grafana/grafana-oss:latest
    ports:
      - '3000:3000'
    volumes:
      - grafana-data:/var/lib/grafana

  prometheus:
    image: prom/prometheus:latest
    ports:
      - 9090:9090
    command:
      - '--config.file=/etc/prometheus/prometheus.yaml'
    volumes:
      - ./config/prometheus.yaml:/etc/prometheus/prometheus.yaml:ro
      - prometheus-data:/prometheus

volumes:
  grafana-data:
    driver: local
  prometheus-data:
    driver: local
EOF
mkdir -p config
cat > config/prometheus.yaml <<'EOF'
global:
  scrape_interval: 15s
scrape_configs:
  - job_name: 'myapp'
    scrape_interval: 5s
    static_configs:
      - targets: ['172.16.0.3:4444']
    metrics_path: '/metrics'
EOF
cat > go.mod <<'EOF'
module myapp

go 1.27.3
EOF
printf 'myapp\n' > .gitignore
```

The handler counts a call on `/` only. The `/metrics` path must not count
itself, or the counter moves at every scrape.

The application and the stack have separate files: the application goes to
`target`, the Compose stack goes to `docker`.

The address `172.16.0.3` is the `target` machine in the playground
network. Check it at Step 4. If it is different, change the address in
`config/prometheus.yaml` before Step 6.

Done when: `main.go`, `compose.yaml`, `config/prometheus.yaml`, `go.mod`
and `.gitignore` exist in the branch root.

### Step 2. Commit and push the branch

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add main.go go.mod compose.yaml config/prometheus.yaml
git commit -m "Add the counter app and the Grafana and Prometheus stack"
git push -u origin 06_observability/01_monitoring_with_grafana_prometheus
```

Done when: `git log --oneline -1` shows the new commit and the push
succeeds.

## In the lab

### Step 3. Start the tutorial

Click **START TUTORIAL** on the lab page. The playground runs for two
hours. All units use the playground `custom-jenkins-l-127630f8`.

Done when: the page shows the tabs `jenkins`, `target`, `docker` and
`kubernetes`.

### Step 4. Build the application on `target`

The startup task installs Go 1.27.3. Run on **target**:

```sh
export PATH=/usr/local/go/bin:$PATH
go version
cd ~
git clone --depth 1 --branch 06_observability/01_monitoring_with_grafana_prometheus \
    https://github.com/esauflores/cs406bkk-ai-assisted-devops.git myapp
cd ~/myapp
go mod tidy
go build -o myapp main.go
hostname -I
```

`go mod tidy` adds the Prometheus client library to `go.mod` and
`go.sum`.

Done when: the output shows `go version go1.27.3`, the build makes the
file `myapp`, and the address of the machine is `172.16.0.3`.

A different address means Step 1 needs the new address in
`config/prometheus.yaml`. Push the change and pull it on both machines.

### Step 5. Start the application and call it

```sh
cd ~/myapp
nohup ./myapp > /tmp/myapp.log 2>&1 &
sleep 2
curl http://localhost:4444/
curl -s http://localhost:4444/metrics | grep api_
```

The application runs in the background, because Prometheus reads it for a
long time. The item runs it in the foreground; the effect is the same.

Done when: the first `curl` gives `{"hello":"world"}`, and the second
gives `api_calls_total 1`.

### Step 6. Start Grafana and Prometheus on `docker`

Run on **docker**:

```sh
cd ~
git clone --depth 1 --branch 06_observability/01_monitoring_with_grafana_prometheus \
    https://github.com/esauflores/cs406bkk-ai-assisted-devops.git stack
cd ~/stack
docker compose up -d
docker compose ps
```

Done when: `docker compose ps` shows `grafana` and `prometheus` as
`running`.

A failure to pull an image is a network problem of the playground. Run
`docker compose up -d` again.

### Step 7. Open the Grafana and Prometheus tabs

The playground has the tabs **Grafana** and **Prometheus** next to the
terminal tabs. They point to the ports 3000 and 9090 of the machine
`docker`.

Click **Grafana**: the login page of Grafana opens. Click **Prometheus**:
the Prometheus interface opens.

Done when: the tab **Prometheus** shows the Prometheus interface, and the
tab **Grafana** shows the login page.

### Step 8. Add Prometheus as a data source

In Grafana, sign in with `admin` / `admin` (the item gives these). Grafana
13.0.2 asks for a new password: click **Skip**.

1. Click **Connections** → **Data sources** → **Add data source**.
2. Select **Prometheus**.
3. **Prometheus server URL**: `http://prometheus:9090`.
4. Click **Save & test**.

Done when: the page shows `Successfully queried the Prometheus API.`

The name `prometheus` is the Compose service name. Docker DNS gives the
address of the container. A message about a DNS lookup means a wrong
name, for example `promehteus`.

### Step 9. See the target in Prometheus

Open the URL of port 9090 and **Status** → **Targets**.

Done when: the target `myapp` shows `UP`, and `Last scrape` is a few
seconds old.

A `DOWN` target shows its `lastError`. The usual causes: a wrong address
in `config/prometheus.yaml`, or the application is not running on
`target:4444`.

### Step 10. Make a dashboard panel

In Grafana:

1. Click **Dashboards** → **New** → **New dashboard**.
2. Click **Add** in the toolbar of the dashboard, then **Panel**.
3. Click **Configure visualization**.
4. In the query row, set **Data source** to `prometheus`.
5. Set **Metric** to `api_calls_total`, then click **Run queries**.
6. Click **Save**, type `myapp` as the title of the dashboard, then
   **Save**.
7. Set the time range to **Last 15 minutes** and the refresh to `5s`.

The panel title stays `New panel`. The title field is in the options of
the panel. A title is optional for the checkpoint.

Then call the application 11 times on **target**:

```sh
for i in $(seq 11); do curl -s -o /dev/null http://localhost:4444/; done
curl -s http://localhost:4444/metrics | grep api_
```

Done when: the panel shows a line that goes up, the counter is 11, and
the header of the lab shows **Tasks 1/1**.

### Step 11. Answer the questions

1. What is the difference between a pull model (Prometheus scrapes
   `/metrics`) and a push model (StatsD)?
2. Why is a counter correct for API calls, and a gauge correct for
   connected users?
3. What is a histogram, and when is it better than a counter?
4. Five replicas of the application expose `/metrics`. How does
   Prometheus read all of them, and how does Grafana show them?
5. Add three metrics for a production web service with the RED method.
   Which incident question does each one answer?
6. The counter goes from about 50 calls in a minute to zero. Name the
   three most probable causes and how to tell them apart.