# Serverless Image Processing Pipeline on AWS

A small Python project that demonstrates the core ideas behind an AWS event-driven, serverless image-processing workflow. It accepts image files, places processing tasks on a queue, resizes and watermarks each image, stores the result, and records processing metadata.

> **Important:** This is a local educational simulation, not a deployed AWS solution. It uses local folders, an in-memory Python queue, SQLite, and Python logging to demonstrate the roles of AWS services without creating AWS resources or charges.

## Target AWS Architecture (design, not deployed)

This is the proposed AWS solution. The Python code below only simulates its core idea locally.

![AWS Architecture](architecture.png)

### Workflow
1. The client requests a pre-signed URL through API Gateway; a Lambda function returns it.
2. The client uploads the image directly to the private S3 source bucket.
3. S3 sends an `ObjectCreated` event to an SQS queue.
4. A starter Lambda reads the queue and starts a Step Functions Standard workflow.
5. The workflow validates, resizes, watermarks and stores the image, records metadata in DynamoDB, and publishes the result to SNS.
6. Processed images are served through CloudFront.

### Services and Design Decisions
| Service | Role | Why |
|---|---|---|
| API Gateway + Lambda | Pre-signed URLs | Secure direct uploads without exposing the bucket |
| S3 (two buckets) | Source and processed images | Durable, cheap; separation prevents recursive triggers |
| SQS + DLQ | Buffer between upload and processing | Retries, absorbs spikes, keeps failed messages |
| Step Functions | Orchestration | Per-step retries and visible execution history |
| Lambda + Pillow layer | Image processing | Pay per use, scales automatically |
| DynamoDB (on-demand) | Metadata: id, upload time, dimensions, status | Low-latency key-value access |
| SNS | Job notifications | Simple publish/subscribe |
| CloudFront | Delivery | Edge caching, low latency |

### Security
- Block Public Access on both buckets; CloudFront reads the processed bucket through Origin Access Control.
- One least-privilege IAM role per function.
- Encryption at rest (SSE) and HTTPS in transit.
- Pre-signed URLs expire after 5 minutes; file type and size are checked in the validate step.

### Reliability
- Managed services run across multiple Availability Zones.
- A message moves to the DLQ after 3 failed receives; a CloudWatch alarm watches the DLQ.
- The queue visibility timeout is at least 6 times the starter Lambda timeout.
- Step Functions tasks use Retry with exponential backoff and a Catch that notifies SNS.

### Cost Optimization
- Pay only for requests and execution time.
- S3 lifecycle: move source images to Standard-IA after 30 days and delete them after 90.
- CloudFront caching reduces S3 requests.

### Future Improvements
Cognito authentication on the upload API, AWS WAF, infrastructure as code (AWS SAM), and X-Ray tracing.

## Local Simulation

## Features

- Submit one or multiple images for processing.
- Queue tasks before processing (SQS concept).
- Resize images to fit within 800 × 800 pixels.
- Add a `PROCESSED` watermark.
- Save processed images as optimized JPEG files.
- Track `QUEUED`, `COMPLETED`, and `FAILED` states in SQLite.
- Record activity and errors in a log file.

## Local architecture

```mermaid
flowchart TD
    A[User submits image] --> B[input/ folder<br/>S3 source bucket concept]
    B --> C[Python Queue<br/>Amazon SQS concept]
    C --> D[Python Worker<br/>AWS Lambda concept]
    D --> E[Resize + Watermark]
    E --> F[output/ folder<br/>S3 destination bucket concept]
    D --> G[SQLite metadata<br/>DynamoDB concept]
    D --> H[logs/pipeline.log<br/>CloudWatch Logs concept]
```

## AWS service mapping

| AWS service / concept | Local implementation | Purpose |
|---|---|---|
| Amazon S3 | `input/` and `output/` folders | Store original and processed images |
| Amazon SQS | Python `queue.Queue` | Decouple submission from processing |
| AWS Lambda | `process_image()` worker function | Process each image as a task |
| Amazon DynamoDB | SQLite database (`metadata.db`) | Store image metadata and status |
| Amazon CloudWatch Logs | `logs/pipeline.log` | Record events and errors |
| IAM | Not implemented; discussed as a deployment security requirement | Restrict service permissions |

## Requirements

- Python 3.9 or newer
- pip

## Run locally

### 1. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Process an image

Put an image in the project folder or provide its full path:

```bash
python main.py process photo.jpg
```

You can submit multiple images in one command:

```bash
python main.py process photo1.png photo2.jpg photo3.jpeg
```

Processed images are saved in `output/`.

### 4. View processing status

```bash
python main.py status
```

The first run creates `input/`, `output/`, `logs/` and `metadata.db` automatically.

## Example output

```text
[QUEUED] photo.jpg (id=12ab34cd)
[SUCCESS] photo.jpg -> output/12ab34cd_photo.jpg
```

The exact ID and output filename will differ on each run.

## Error handling

If a file cannot be opened or processed, the task is marked `FAILED`, the error is saved in SQLite, and the exception is written to `logs/pipeline.log`. This demonstrates basic failure visibility. A production AWS design would normally use SQS retries and a Dead-Letter Queue (DLQ) for messages that repeatedly fail.

## Reliability and security considerations

For a real AWS deployment:

- Configure least-privilege IAM roles for Lambda and other services.
- Use an SQS Dead-Letter Queue and appropriate retry settings.
- Encrypt stored objects and metadata.
- Validate file type and file size before processing.
- Monitor failures and processing latency with CloudWatch alarms.
- Avoid making uploaded objects publicly accessible; serve authorized content through an appropriate access mechanism.

## Limitations

- The Python queue is in-memory: tasks are lost when the program exits.
- The worker runs in the same process; it is not an independently scaled Lambda service.
- SQLite is a local substitute, not a distributed NoSQL database.
- No API Gateway, authentication, CloudFront, SNS, or actual AWS deployment is included.

These simplifications keep the demonstration fast, free, and easy to run while preserving the main event-driven workflow.

## Project structure

```text
serverless_image_pipeline/
├── input/                 # Original images
├── output/                # Processed images
├── logs/                  # Application logs
├── main.py                # Queue, worker, image processing, metadata
├── requirements.txt
├── architecture.png       # AWS design diagram
├── README.md
└── .gitignore
```

## Conclusion

This project demonstrates an event-driven processing pipeline and explains how storage, message queuing, compute, metadata, and monitoring responsibilities map to AWS services. It is intended as a course learning/demo project and not as a production-ready AWS deployment.
