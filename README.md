# ☁️ AWS Cloud Resume — Giovani David Perez

A beginner-friendly, serverless **cloud resume** built on AWS. The resume website is hosted on **Amazon S3**, and a live **visitor counter** is powered by **Amazon API Gateway**, **AWS Lambda (Python 3.12)** and **Amazon DynamoDB**. Everything is defined as code with **AWS SAM**.

![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900?logo=amazonaws&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![SAM](https://img.shields.io/badge/IaC-AWS%20SAM-blue)

## 📖 Overview

This is my first hands-on AWS project, built right after completing all **13 modules of AWS Cloud Practitioner Essentials**. I wanted to turn the concepts from the course (compute, storage, databases, networking, security and the shared responsibility model) into something real that I can share.

Every time someone opens the resume, the page calls a small API that adds 1 to a counter stored in DynamoDB and shows the new total on the page.

**What I learned / practiced:**
- Hosting a static website on Amazon S3
- Writing a Python AWS Lambda function with `boto3`
- Exposing Lambda through an API Gateway HTTP API with CORS
- Storing data in DynamoDB with atomic updates
- Applying least-privilege IAM permissions
- Defining infrastructure as code with AWS SAM
- Automating tests with GitHub Actions

## 🏗️ Architecture

```mermaid
flowchart LR
    V[Visitor's browser] -->|HTTPS| S3[S3 Static Website<br/>frontend/]
    S3 -->|POST /visitors| API[API Gateway<br/>HTTP API]
    API --> L[Lambda<br/>Python 3.12]
    L -->|UpdateItem ADD 1| D[(DynamoDB<br/>visitor count)]
    L -->|count| API
    API -->|JSON response| S3
```

1. A visitor opens the website, which is served from an **S3** bucket.
2. `frontend/app.js` sends `POST /visitors` to the **API Gateway HTTP API**.
3. API Gateway invokes the **Lambda** function.
4. Lambda atomically increments the counter in **DynamoDB** (`ADD count 1`) and returns `{ "count": <number> }`.
5. The page displays the count in the header badge and the footer.

## 🧰 Tech stack & AWS services

| Service / tool | Purpose |
| --- | --- |
| **Amazon S3** | Hosts the static resume website (`index.html`, `styles.css`, `app.js`) |
| **Amazon API Gateway (HTTP API)** | Public `POST /visitors` and `GET /visitors` endpoints with CORS |
| **AWS Lambda (Python 3.12)** | Increments and returns the visitor count |
| **Amazon DynamoDB** | Stores the visitor count (on-demand / pay-per-request billing) |
| **AWS IAM** | Least-privilege policy: Lambda can only `GetItem`/`UpdateItem` on the counter table |
| **AWS SAM** | Infrastructure as code + build/deploy tooling |
| **GitHub Actions** | Runs unit tests and validates `template.yaml` on every push/PR |
| HTML, CSS, JavaScript | Responsive resume front end with dark/light mode |

> 💡 These services are designed to fit within the AWS Free Tier for a personal project, but always check current AWS pricing and **delete the stack when you're done** (see [Cleanup](#-cleanup)).

## 📁 Repository structure

```text
aws-cloud-resume/
├── .github/workflows/ci.yml   # GitHub Actions: unit tests + template validation
├── backend/
│   ├── app.py                 # Lambda handler (visitor counter)
│   ├── requirements.txt       # boto3 (already included in the Lambda runtime)
│   └── tests/
│       └── test_app.py        # Unit tests (unittest + unittest.mock)
├── frontend/
│   ├── index.html             # Resume page (edit the placeholder sections)
│   ├── styles.css             # Styling, responsive, dark/light mode
│   └── app.js                 # Calls the visitor API (set API_URL here)
├── template.yaml              # AWS SAM template (all infrastructure)
├── .gitignore
└── README.md
```

## 🚀 Deployment guide

### Prerequisites
- An AWS account
- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) installed
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) installed
- Git

Check the installs:

```bash
aws --version
sam --version
```

### 1. Configure your AWS credentials

```bash
aws configure
# AWS Access Key ID, Secret Access Key, default region (e.g. us-east-1), output format: json
```

> Tip: use an IAM user or IAM Identity Center credentials rather than your root account.

### 2. Clone this repository

```bash
git clone https://github.com/giovanidavidperez/aws-cloud-resume.git
cd aws-cloud-resume
```

### 3. Build and deploy the backend

```bash
sam build
sam deploy --guided
```

Suggested answers for the guided prompts:

| Prompt | Suggested answer |
| --- | --- |
| Stack Name | `aws-cloud-resume` |
| AWS Region | `us-east-1` (or your preferred region) |
| Confirm changes before deploy | `y` |
| Allow SAM CLI IAM role creation | `y` |
| Disable rollback | `n` |
| VisitorCountFunction has no authentication. Is this okay? | `y` (it's a public visitor counter) |
| Save arguments to configuration file | `y` |

When the deploy finishes, SAM prints the **Outputs**:

| Output | What it's for |
| --- | --- |
| `WebsiteURL` | Open this in your browser to see your resume |
| `WebsiteBucketName` | The S3 bucket to upload the front end to |
| `VisitorApiUrl` | Paste this into `frontend/app.js` |
| `DynamoDBTableName` | The table storing the visitor count |

### 4. Connect the front end to the API

Open `frontend/app.js` and replace the placeholder with your `VisitorApiUrl` output:

```js
const API_URL = "https://abc123xyz.execute-api.us-east-1.amazonaws.com";
```

Also edit `frontend/index.html` to fill in the sections marked `<!-- Edit with your details -->`.

### 5. Upload the front end to S3

```bash
aws s3 sync frontend/ s3://<WebsiteBucketName>/ --delete
```

### 6. Open your website

Open the `WebsiteURL` output in your browser, for example:

```text
http://<WebsiteBucketName>.s3-website-<region>.amazonaws.com
```

You should see your resume and the visitor counter go up. 🎉

### Updating later

```bash
sam build && sam deploy          # backend / infrastructure changes
aws s3 sync frontend/ s3://<WebsiteBucketName>/ --delete   # front-end changes
```

## 🧪 Run the tests locally

```bash
python -m pip install -r backend/requirements.txt
python -m unittest discover -s backend/tests -v
```

The tests mock DynamoDB, so they don't need an AWS account or internet access.

Validate the SAM template:

```bash
sam validate --lint
# or
pip install cfn-lint && cfn-lint template.yaml
```

Preview the website locally by opening `frontend/index.html` in your browser (the counter shows a friendly "not connected yet" message until `API_URL` is set).

## 🔌 API

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/visitors` | Increments the visitor count and returns it |
| `GET` | `/visitors` | Returns the current visitor count without changing it |

Example response:

```json
{ "count": 42 }
```

## 🧹 Cleanup

To avoid any unexpected charges, delete everything when you're finished:

```bash
aws s3 rm s3://<WebsiteBucketName> --recursive
sam delete --stack-name aws-cloud-resume
```

## 🔗 Connect

- GitHub: [github.com/giovanidavidperez](https://github.com/giovanidavidperez)
- LinkedIn: [linkedin.com/in/giovanidavidperez](https://www.linkedin.com/in/giovanidavidperez/)
