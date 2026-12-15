<!-- Source: https://labs.iximiuz.com/tutorials/aws-serverless-cs406bkk26-2cd733f0 -->

# Serverless - AWS Lambda

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Linux](https://labs.iximiuz.com/tutorials?category=linux)[Networking](https://labs.iximiuz.com/tutorials?category=networking)

Learn what serverless is and how it works using AWS Lambda as example.

[#aws](https://labs.iximiuz.com/tutorials?tag=aws)

> **How to watch this tutorial:** code along or just watch — pick one.

> **Prerequisites:** same as the previous tutorial — an AWS account, an IAM user with programmatic access **plus** the `AWSLambda_FullAccess` and `IAMFullAccess` policies attached (creating Lambda functions also requires creating an execution role). If you completed `aws configure` in the previous session and didn't change accounts, your credentials are already on the `target` machine.

> **Cost:** Lambda's free tier is 1M requests + 400 000 GB-seconds per month — generous enough that you won't hit it in this lab. Still, **destroy your function at the end**: a stuck loop or a Function URL left public is a real risk.

## AWS Lambda

Verify your credentials still work (same `target` machine as the AWS intro):

```
aws sts get-caller-identity
```

We'll cover **two paths** in this tutorial: the Console (UI) path first to build the mental model, then the Terraform (IaC) path so you can commit your function to git like every other artifact in this course.

### Path A — Console: create a Node.js Lambda

*Lambda Function*

In Console → Lambda → Create function → "Author from scratch" → Runtime `Node.js 20.x`. Replace the default `index.mjs` with:

```
export const handler = async (event) => ({
  statusCode: 200,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: 'hello from Lambda',
    node: process.version,
    requestPath: event.rawPath,
  }),
});
```

The shape `{ statusCode, headers, body }` is what the Function URL integration expects when you return a "structured" response. Hit **Deploy**.

Then **Configuration → Function URL → Create** — `Auth type: NONE`, `Invoke mode: BUFFERED`. AWS gives you a public URL of the form `https://<random>.lambda-url.<region>.on.aws/`.

Hit your URL with `curl`. You should see the JSON body printed.

You don't always need a Function URL — if your trigger is something else (S3 PUT, SNS, EventBridge schedule, API Gateway), the function is invoked directly without an HTTP-facing entry point.

*Lambda AWS UI*

### What happens under the hood?

- AWS rapidly creates a virtual machine running your code
- After a cooldown period the function is terminated and unloaded, saving cloud resources.
- Whenever a new request comes, AWS again rapidly creates a virtual machine on-demand, setting up load-balancer, serving your code.

> **✓ Checkpoint** — your Lambda is deployed, has a public Function URL, returns JSON on invocation. You've seen the trigger-based execution model in action.

> **Ask the agent:** *"A Lambda function has an 'execution role' in IAM. How is this the same pattern as an EC2 instance profile (which I learned yesterday), and how is it different? If my Lambda needs to read from an S3 bucket, what specific IAM permissions does the execution role need, and who attaches them — Lambda or me?"*  
> Follow-up: *"If I invoke my Lambda 10,000 times in a second, what happens? Is AWS creating 10,000 VMs? What's the concurrency model?"*

*Load Balancer works as a trigger*

### Path B — Terraform: the same Lambda, as code

Click-through Lambda is fine for one-off exploration, but anything that needs to live more than a day belongs in version control. The same Lambda, expressed as IaC:

```
# main.tf
provider "aws" {
  # picks up profile/region from ~/.aws/config
}

# Execution role — the IAM identity Lambda assumes when it runs.
data "aws_iam_policy_document" "assume_lambda" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda" {
  name               = "cs406bkk26-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.assume_lambda.json
}

# Minimal: write logs to CloudWatch.
resource "aws_iam_role_policy_attachment" "logs" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_lambda_function" "main" {
  function_name    = "cs406bkk26-hello"
  role             = aws_iam_role.lambda.arn
  handler          = "index.handler"
  runtime          = "nodejs20.x"
  filename         = "function.zip"
  source_code_hash = filebase64sha256("function.zip")
  timeout          = 5
}

resource "aws_lambda_function_url" "main" {
  function_name      = aws_lambda_function.main.function_name
  authorization_type = "NONE"
}

output "url" { value = aws_lambda_function_url.main.function_url }
```

Bundle the handler and apply:

```
zip function.zip index.mjs
terraform init && terraform apply
curl "$(terraform output -raw url)"
```

> **Compare to Path A.** The Console path implicitly created an execution role for you, hid the assume-role policy, hid the Function URL config behind a button. Here those are all explicit, named, and committable to git. That's the principle-3 transfer beat: **the artifact (function.zip) and the contract (main.tf) travel with your source.** Same idea as the Jenkinsfile in week 1, different cloud-resource flavor.

> **Ask the agent — transfer:** *"Translate the AWS Console click-through I just did (Lambda function + Function URL + execution role) into Terraform, and explain why each block exists. Which AWS UI 'gestures' map to which Terraform resources? Which gestures HAVE no equivalent and tell me I'm doing something the IaC tool can't capture?"*

### Triggers

- Can be much more than load balancer
- New S3 object
- New message in SNS queue

## Conclusion

It's a nice tool in any developer's toolbelt. Knowing pros and cons are vital for making a decision on a technology.

### What are the benefits?

- Cost effective!
- Less complexity for managing infrastructure, easy to start. Even a smallest piece of infrastructure needs maintenance.
- Own less, do more.

### What are the downsides?

- More complexity for managing infrastructure
- Debugging and local development
- Cost of error can be VERY high (recursive calls)
- Startup timeouts are not easy to fix
- Default timeout 15s before the application got brutally killed, can be tricky to debug.
- Not the same as the rest of your code! Not the same observability tools.

## Examples

- On API call: create a PDF and save it / send it to a customer via SMS (simple mail service).
- On a new S3 object: process a file, generate a report from CSV and push it somewhere.
- On notification: cloud resource created manually, notify the team via Slack.

## Cleanup — DON'T SKIP

Whichever path you took, tear down at the end:

- **Console path:** Lambda → Functions → select your function → Actions → Delete. Then IAM → Roles → delete the auto-created execution role.
- **Terraform path:** `terraform destroy` (and verify with `aws lambda list-functions --output table`).

The function's CloudWatch log group can outlive both deletion paths. This example does not manage it in Terraform. After destroying the function, remove only this lab's group in the same AWS account and region:

```
aws logs delete-log-group --log-group-name /aws/lambda/cs406bkk26-hello
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/cs406bkk26-hello \
  --query 'logGroups[].logGroupName'
```

Use your actual function name if you changed it. For the Console path, use the Console-created function's name. If the function was never invoked, the group may not exist; a not-found response then means there is nothing to delete.

Lambda's free tier covers far more than this lab uses, but a Function URL with `Auth type: NONE` left running is a tiny piece of public-internet attack surface — clean it up.

## Deepen your understanding

Ask your agent to explain one concept from this tutorial you're least sure about.

Candidates:

- What's a "cold start" in Lambda, why does it exist, and how does it affect application design?
- What's the relationship between a Lambda function URL and Amazon API Gateway? When should I use each?
- How does Lambda's execution role relate to the EC2 instance profile from the previous tutorial? (They're both IAM roles — but used by different compute services.)
- If I have a Python script that runs for 10 minutes, can I run it as a Lambda? What about 2 hours? What's the appropriate AWS service for long-running tasks?
