# Serverless Image Processing Pipeline (Local Simulation)

A small Python project that demonstrates the core ideas behind an AWS event-driven, serverless image-processing workflow. It accepts image files, places processing tasks on a queue, resizes and watermarks each image, stores the result, and records processing metadata.

> **Important:** This is a local educational simulation, not a deployed AWS solution. It uses local folders, an in-memory Python queue, SQLite, and Python logging to demonstrate the roles of AWS services without creating AWS resources or charges.

## Features

- Submit one or multiple images for processing.
- Queue tasks before processing (SQS concept).
- Resize images to fit within 800 × 800 pixels.
- Add a `PROCESSED` watermark.
- Save processed images as optimized JPEG files.
- Track `QUEUED`, `COMPLETED`, and `FAILED` states in SQLite.
- Record activity and errors in a log file.

## Architecture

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
.venv\\Scripts\\Activate.ps1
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
python main.py process input/sample.jpg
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

The first run creates `metadata.db` and the `logs/` file automatically.

## Example output

```text
[QUEUED] input/sample.jpg (id=12ab34cd)
[SUCCESS] sample.jpg -> output/12ab34cd_sample.jpg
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
├── README.md
└── .gitignore
```

## Conclusion

This project demonstrates an event-driven processing pipeline and explains how storage, message queuing, compute, metadata, and monitoring responsibilities map to AWS services. It is intended as a course learning/demo project and not as a production-ready AWS deployment.
