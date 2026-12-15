<!-- Source: https://labs.iximiuz.com/tutorials/monitoring-with-grafana-prometheus-cs406bkk26-f1863adb -->

# Introduction to Observability

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Observability](https://labs.iximiuz.com/tutorials?category=observability)

Add observability capabilities to your application with Grafana and Prometheus stack

[#docker](https://labs.iximiuz.com/tutorials?tag=docker)

> **How to watch this tutorial:** code along or just watch — pick one.

## Intoduction to Observability

The end goal is to understand, how does your application work and how it affects the runtime environment, in order to understand how to scale and what are the requirements to CPU, memory and disk.

Two major components are Time-Series Database with your metrics. For example: InfluxDB, Prometheus.
And the second is the visualisation engine, which is Grafana.

Prometheus goal is to scrape the metrics from different sources and store it in very efficient manner in its TSDB. Grafana uses this TSDB to visualise metrics.

*Prometheus and Grafana Architecture*

### Prometheus-compatible Exporters

- node-exporter to understand VM resources
- cadvisor to understand containers
- your own exporter to understand your application metrics

compose.yaml

```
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
    volumes:
      - prometheus-data:/prometheus

volumes:
  grafana-data:
    driver: local
  prometheus-data:
    driver: local
```

### Starting Grafana and Prometheus

```
docker compose up
```

Open Grafana Tab and use login: `admin` and password: `admin`

### Adding Prometheus as a source

Open `Grafana → Data Sources → Add data source`, select `Prometheus`, and set the **Prometheus server URL** to:

```
http://prometheus:9090
```

That's the *Compose service name* — Docker's embedded DNS resolves it to the prometheus container. Then **Save & test** — should turn green.

> **Common typo:** `promehteus` (extra `h`). If "Save & test" fails with "DNS lookup", check spelling.

> **✓ Checkpoint** — Grafana and Prometheus are running, and Grafana can see Prometheus as a data source. Prometheus itself isn't scraping your app yet — that comes next.

### Adding scraping configuration for your application

Create a `config/` folder next to your `compose.yaml`, and put `prometheus.yaml` inside it:

```
mkdir -p config
```

`config/prometheus.yaml`:

```
global:
  scrape_interval: 15s
scrape_configs:
  - job_name: 'myapp'
    scrape_interval: 5s
    static_configs:
      - targets: ['172.16.0.3:4444']
    metrics_path: '/metrics'
```

> **The IP `172.16.0.3:4444`** is the playground's `target` machine on its internal network. Prometheus running in a container on `docker` machine can reach it because both VMs share the same playground subnet. In your real environment, this would be a service hostname or load balancer DNS.

Change `compose.yaml` to mount the config and tell Prometheus where to find it:

```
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
```

and start it again. Open "Prometheus" and check "targets" tab.

## Adding Prometheus client to our application

The goal is to expose a metrics endpoint on `/metrics` using the Prometheus client library.

The startup task installs checksum-verified Go 1.27.3 on **target**. Wait for initialisation to finish, then add it to this terminal's PATH:

```
export PATH=/usr/local/go/bin:$PATH
go version
```

In your app folder (a fresh one is fine — `mkdir ~/myapp && cd ~/myapp`), create `main.go`:

```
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
        counter.Inc()        // skip favicon.ico and friends
    }
    jsonOutput, _ := json.Marshal(map[string]string{"hello": "world"})
    fmt.Fprintln(w, string(jsonOutput))
}

func main() {
    http.HandleFunc("/", handler)
    http.Handle("/metrics", promhttp.Handler())   // exposes the metrics Prometheus scrapes
    fmt.Println("Server :4444")
    http.ListenAndServe(":4444", nil)
}
```

Initialise the module, fetch the dependency, and build:

```
go mod init myapp
go mod tidy
go build -o myapp main.go
```

Run it on `target:4444` (foreground for this lab, in real life it'd be a systemd unit — see the deployment tutorial):

```
./myapp
```

Verify with two curls:

```
curl http://localhost:4444/                     # hits the handler, increments the counter
curl http://localhost:4444/metrics | grep api_  # should show api_calls_total counter
```

Now back in the Prometheus tab (port 9090), open **Status → Targets** — your `myapp` target should be green/UP within ~5s. If it stays DOWN, check `lastError` for the cause: most often a typo in the `targets:` IP, or the app isn't running on :4444.

> **Hint: Login to Jenkins**
>
> Open Jenkins tab and sign in with username `admin` and password `admin`.
>
> > **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

> **Hint: Connect your Jenkins Pipeline**
>
> ## Jenkins Pipeline Setup
>
> Connect the existing repository from the previous step.
>
> 1. Run Seed-Remote job and put your repository url.
> 2. Open the dashboard and navigate to the new job.
> 3. Run the job you've created on the previous step.

## Creating own dashboard

Once you've deployed application, exposed metrics and set up Prometheus to scrape it, let's create a visualisation.

> **✓ Checkpoint** — you have a Grafana panel showing a live metric from your application. When you `curl` the app, the panel updates. This is observability at its simplest: your code knows about events, it exposes them as metrics, Prometheus scrapes them, Grafana shows them.

> **Ask the agent:** *"I have a Go web app with a `promauto.NewCounter` counting API calls. Suggest three more metrics that would be valuable for a production web service, and explain WHY each one matters: what question does it answer during an incident? Use the RED method (Rate, Errors, Duration) as a framing."*  
> Follow-up: *"If the counter stopped incrementing at a steady rate of ~50/min and then went to zero, what are the three most likely causes — and how would I distinguish them?"*

## Alerting

The next step is to add alerting for your application, to understand if something goes wrong.

There are two ways to do this: Grafana and Prometheus. Both can do alerting, though Prometheus doesn't have a UI for Alert management.

## Going further (optional, after class)

If this was the most interesting session of the course for you, here's what to read next:

- **Grafana's own tutorial library**: <https://grafana.com/tutorials/>
- **Prometheus documentation**: <https://prometheus.io/docs/prometheus/latest/getting_started/>
- **The USE method** (Utilization, Saturation, Errors) by Brendan Gregg — a framework for deciding what to measure on any resource: <http://www.brendangregg.com/usemethod.html>
- **The RED method** (Rate, Errors, Duration) by Tom Wilkie — a framework specifically for request-driven services
- **SRE book** (free online) by Google — the SLO / error budget chapter: <https://sre.google/sre-book/>

Observability has a lot more depth than one session can cover (logs, traces, OpenTelemetry, alerting best practices). This tutorial gives you enough to instrument an app; the reading above goes three levels deeper.

## Deepen your understanding

Ask your agent to explain one concept from this tutorial you're least sure about.

Candidates:

- What's the difference between Prometheus' "pull model" (scraping `/metrics`) and other systems' "push model" (StatsD, application pushes metrics)? Tradeoffs?
- Why do we use a counter for API calls but would use a gauge for "currently connected users"? What's the semantic difference?
- What's a histogram metric, and when would I use one instead of a counter? (Hint: latency.)
- If I deploy 5 replicas of my app behind a load balancer, and each exposes `/metrics`, how does Prometheus handle scraping all of them and how does Grafana visualize them together?
