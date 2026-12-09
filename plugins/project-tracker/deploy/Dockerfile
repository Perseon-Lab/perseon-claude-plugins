# Project Tracker — always-on container image.
#
# Build (from the repository root):
#   docker build -t project-tracker -f deploy/Dockerfile .
# Run:
#   docker run -d --name project-tracker \
#     -p 127.0.0.1:4720:4720 \
#     -v /absolute/path/to/your/projects:/projects \
#     project-tracker
#
# The base image is pinned to the multi-arch index digest of python:3.12-slim
# (verify with: docker buildx imagetools inspect python:3.12-slim).
# Loopback-only publishing and the /projects mount are covered in docs/ALWAYS-ON.md.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /app
COPY serve.py .
COPY static/ static/
COPY template/ template/
COPY demo/ demo/
EXPOSE 4720
CMD ["python3", "serve.py", "--host", "0.0.0.0", "--port", "4720"]
