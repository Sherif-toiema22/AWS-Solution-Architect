# Submission checklist

Before submitting:

1. Install dependencies: `pip install -r requirements.txt`
2. Run the application with a real image: `python main.py process path/to/image.jpg`
3. Confirm that a processed JPEG appears in `output/`.
4. Run `python main.py status` and confirm the record is `COMPLETED`.
5. Open `logs/pipeline.log` and confirm the processing event was recorded.
6. Add one screenshot of the terminal and one screenshot of the processed image to your course submission if screenshots are required.
7. Push the project folder to a public GitHub repository if required by the course.

Suggested Git commands:

```bash
git init
git add .
git commit -m "Add local serverless image processing pipeline"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/serverless-image-pipeline.git
git push -u origin main
```

Replace the remote URL with your own repository URL.
