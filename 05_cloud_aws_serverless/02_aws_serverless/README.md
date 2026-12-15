# Serverless - AWS Lambda (tutorial)

- Status: skipped on 2026-12-15. The account has no AWS access, so the
  Terraform steps cannot run. The files are in the branch, and the steps
  are ready for an account with the policies `AWSLambda_FullAccess` and
  `IAMFullAccess`.
- [Lab page](https://labs.iximiuz.com/tutorials/aws-serverless-cs406bkk26-2cd733f0)
- Check: `setup_aws_cli`. The playground runs it at start, on the machine
  `target`. It verifies the AWS CLI.

The item text is in [description.md](description.md). The playground is
`custom-jenkins-l-127630f8`. It has one machine, `target`.

The tutorial has two paths. Path A uses the AWS Console. Path B uses
Terraform. This project takes Path B, because the files go into Git. The
item says: "code along or just watch — pick one".

The Lambda free tier covers one million requests in a month. The lab uses
a small part of it. Clean up at Step 10: a public Function URL is a real
risk.

## The way to follow

| Step | Where | What |
|---|---|---|
| 1 | workstation | Write `index.mjs` and `main.tf`. |
| 2 | workstation | Commit and push the branch. |
| 3 | lab page | Click **START TUTORIAL**. |
| 4 | target | Install Terraform. |
| 5 | target (you) | Configure the AWS CLI. |
| 6 | target | Verify the identity. |
| 7 | target | Clone the branch. |
| 8 | target | Apply the Terraform files. |
| 9 | target | Call the Function URL. |
| 10 | target | Destroy the resources. |

Steps 5 is yours, because it uses a secret. Step 3 starts the clock on the
playground: it stops after two hours.

## Preparation on the workstation

### Step 1. Write the handler and the Terraform file

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > index.mjs <<'EOF'
export const handler = async (event) => ({
  statusCode: 200,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: 'hello from Lambda',
    node: process.version,
    requestPath: event.rawPath,
  }),
});
EOF
cat > main.tf <<'EOF'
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
EOF
printf 'function.zip\n.terraform/\nterraform.tfstate*\n' > .gitignore
```

The response shape `{ statusCode, headers, body }` is the structured
response that a Function URL expects.

`index.mjs` is an ES module. Node.js 20.x finds it, so the handler stays
`index.handler`.

The state file stays out of Git: it can hold secret values.

Done when: `index.mjs`, `main.tf` and `.gitignore` exist in the branch
root.

### Step 2. Commit and push the branch

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add index.mjs main.tf .gitignore
git commit -m "Add the Lambda function and its Terraform contract"
git push -u origin 05_cloud_aws_serverless/02_aws_serverless
```

Done when: `git log --oneline -1` shows the new commit and the push
succeeds.

## In the lab

### Step 3. Start the tutorial

Click **START TUTORIAL** on the lab page. The playground runs for two
hours. All units use the playground `custom-jenkins-l-127630f8`.

Done when: the page shows the tab `target`, and the header shows
**Tasks 1/1**.

### Step 4. Install Terraform and zip

The machine has the AWS CLI 2.44. It has no Terraform and no `zip`.
Install the release 1.17.3 and the `zip` package:

```sh
cd /tmp
curl -sSLo tf.zip https://releases.hashicorp.com/terraform/1.17.3/terraform_1.17.3_linux_amd64.zip
unzip -o -q tf.zip -d /tmp/tf
sudo install -m 755 /tmp/tf/terraform /usr/local/bin/terraform
sudo apt-get install -y -q zip
terraform version && zip -v | head -2
```

Done when: the output shows `Terraform v1.17.3` and the version of `zip`.

### Step 5. Configure the AWS CLI (your step)

Type the access key in the `target` terminal. Keep the key out of the chat
and out of Git. The IAM user needs the policies `AWSLambda_FullAccess` and
`IAMFullAccess`.

```sh
aws configure
```

Give the access key ID, the secret access key, the region (for example
`us-east-1`) and the output format `json`.

Done when: `~/.aws/credentials` exists.

### Step 6. Verify the identity

```sh
aws sts get-caller-identity
```

Done when: the output shows your account ID and your IAM user.

A failure `Unable to locate credentials` means Step 5 is not complete.
An `AccessDenied` here means the key is wrong or expired.

### Step 7. Clone the branch

```sh
cd ~
git clone --depth 1 --branch 05_cloud_aws_serverless/02_aws_serverless \
    https://github.com/esauflores/cs406bkk-ai-assisted-devops.git lambda
cd ~/lambda
zip -q function.zip index.mjs
ls && unzip -l function.zip
```

Done when: `ls` shows `main.tf`, `index.mjs` and `function.zip`.

### Step 8. Apply the Terraform files

```sh
cd ~/lambda
terraform init && terraform apply -auto-approve
```

Terraform makes four resources: the role, the policy attachment, the
function and the Function URL. The role comes first, because the function
refers to its ARN.

Done when: the output shows `Apply complete` and the `url` output.

### Step 9. Call the Function URL

```sh
curl "$(terraform output -raw url)"
```

Done when: the response is the JSON body with `hello from Lambda`, the
Node.js version and the request path.

The first call is slow: AWS creates the machine for the function. A later
call is fast. This is a cold start.

### Step 10. Destroy the resources

```sh
cd ~/lambda
terraform destroy -auto-approve
aws lambda list-functions --output table
aws logs delete-log-group --log-group-name /aws/lambda/cs406bkk26-hello
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/cs406bkk26-hello \
  --query 'logGroups[].logGroupName'
```

Done when: the table has no `cs406bkk26-hello` function, and the last
command gives an empty list. A `ResourceNotFoundException` from the
`delete-log-group` call means the function never ran, so the group does
not exist. This is a correct result.

Terraform does not manage the log group. The function can make the group
again when the group name is in the code, so delete it last.

### Step 11. Answer the questions

1. A Lambda function has an execution role. How is this the same pattern
   as the EC2 instance profile? How is it different?
2. If the function reads an S3 bucket, which permissions does the role
   need, and who attaches them: Lambda or you?
3. If you invoke the function 10 000 times in one second, does AWS create
   10 000 machines? What is the concurrency model?
4. Which AWS Console gestures have no Terraform resource?
5. What is a cold start, and how does it change the application design?
6. What is the difference between a Function URL and Amazon API Gateway?
7. A Python script runs for ten minutes. Can it be a Lambda? What about
   two hours?